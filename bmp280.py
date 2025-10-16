from machine import I2C
from time import sleep
from ustruct import unpack

# constants
BMP280_I2C_ADDRESS = 0x77  # of 0x76 afhankelijk van jouw module

# registers etc
REG_DIG_T1 = 0x88
REG_DIG_T2 = 0x8A
REG_DIG_T3 = 0x8C
REG_DIG_P1 = 0x8E
REG_DIG_P2 = 0x90
REG_DIG_P3 = 0x92
REG_DIG_P4 = 0x94
REG_DIG_P5 = 0x96
REG_DIG_P6 = 0x98
REG_DIG_P7 = 0x9A
REG_DIG_P8 = 0x9C
REG_DIG_P9 = 0x9E

REG_CONTROL = 0xF4
REG_CONFIG = 0xF5
REG_PRESSURE_MSB = 0xF7
REG_PRESSURE_LSB = 0xF8
REG_PRESSURE_XLSB = 0xF9
REG_TEMP_MSB = 0xFA
REG_TEMP_LSB = 0xFB
REG_TEMP_XLSB = 0xFC

OSRS_T = 1  # oversampling temp x1
OSRS_P = 1  # oversampling press x1
MODE_NORMAL = 3

class BMP280:
    def __init__(self, i2c, addr=BMP280_I2C_ADDRESS):
        self.i2c = i2c
        self.addr = addr
        # uitlezen van calibratie data
        self._read_calibration()
        # config instellingen
        self.i2c.writeto_mem(self.addr, REG_CONTROL, bytes([(OSRS_T << 5) | (OSRS_P << 2) | MODE_NORMAL]))
        self.i2c.writeto_mem(self.addr, REG_CONFIG, bytes([0]))  # eenvoudige config

    def _read_calibration(self):
        # lees de calibratiewaarden
        calib = self.i2c.readfrom_mem(self.addr, REG_DIG_T1, 24)
        # unpacken; de calibratie data bestaat uit unsigned en signed 16-bit waarden
        (self.dig_T1, self.dig_T2, self.dig_T3,
         self.dig_P1, self.dig_P2, self.dig_P3,
         self.dig_P4, self.dig_P5, self.dig_P6,
         self.dig_P7, self.dig_P8, self.dig_P9) = unpack("<HhhHhhhhhhhh", calib)

    def read_raw_temp(self):
        data = self.i2c.readfrom_mem(self.addr, REG_TEMP_MSB, 3)
        msb, lsb, xlsb = data
        raw = ((msb << 16) | (lsb << 8) | xlsb) >> 4
        return raw

    def read_raw_pressure(self):
        data = self.i2c.readfrom_mem(self.addr, REG_PRESSURE_MSB, 3)
        msb, lsb, xlsb = data
        raw = ((msb << 16) | (lsb << 8) | xlsb) >> 4
        return raw

    def compensate_temperature(self, raw_temp):
        # berekening van interim t_fine, temperatuur in °C
        var1 = (raw_temp / 16384.0 - self.dig_T1 / 1024.0) * self.dig_T2
        var2 = ((raw_temp / 131072.0 - self.dig_T1 / 8192.0) ** 2) * self.dig_T3
        self.t_fine = var1 + var2
        temp = self.t_fine / 5120.0
        return temp

    def compensate_pressure(self, raw_press):
        var1 = self.t_fine / 2.0 - 64000.0
        var2 = var1 * var1 * self.dig_P6 / 32768.0
        var2 = var2 + var1 * self.dig_P5 * 2.0
        var2 = var2 / 4.0 + self.dig_P4 * 65536.0
        var1 = (self.dig_P3 * var1 * var1 / 524288.0 + self.dig_P2 * var1) / 524288.0
        var1 = (1.0 + var1 / 32768.0) * self.dig_P1
        if var1 == 0:
            return 0  # om deling door nul te voorkomen
        p = 1048576.0 - raw_press
        p = ((p - var2 / 4096.0) * 6250.0) / var1
        var1 = self.dig_P9 * p * p / 2147483648.0
        var2 = p * self.dig_P8 / 32768.0
        pressure = p + (var1 + var2 + self.dig_P7) / 16.0
        return pressure

    def read(self):
        raw_t = self.read_raw_temp()
        temp = self.compensate_temperature(raw_t)
        raw_p = self.read_raw_pressure()
        pressure = self.compensate_pressure(raw_p)
        return temp, pressure  # temp in °C, pressure in Pa