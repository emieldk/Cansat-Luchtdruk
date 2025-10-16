import time
from scheduler import Scheduler, Task
from bmp280 import *

bmp = BMP280(i2c)

u = 0
temperatuur1 = 0
luchtdruk1 = 0
L = 0.0065
R = 287.05
g = 9.80665
led_state = [0, 0, 0]
bmp280lst = [0, 0, 0]

while u < 200:
    temperatuur, luchtdruk = bmp.read()
    temperatuur1 += temperatuur
    luchtdruk1 += luchtdruk
    time.sleep_ms(1)
    u += 1
    
temperatuur1 /= 200
luchtdruk1 /= 200

def led_1 ():
    if led_state[0] == 0:
        neopix[0] = (255, 0, 0)
        neopix.write()
        led_state[0] = 1
    else:
        neopix[0] = (0, 0, 0)
        neopix.write()
        led_state[0] = 0
    
def led_2 ():
    if led_state[1] == 13:
        neopix[1] = (255, 255, 255)
        neopix.write()
        led_state[1] = 0
    else:
        neopix[1] = (0, 0, 0)
        neopix.write()
        led_state[1] = led_state[1] + 1
        
def led_3 ():
    neopix[3] = (0, 0, 255)
    neopix.write()

def bmp_280 ():
    t, p = bmp.read()
    bmp280lst[0] += p
    bmp280lst[1] += t
    bmp280lst[2] += 1 

def display ():

    z = ((temperatuur1 + 273.15)/L)*(1-((bmp280lst[0]/bmp280lst[2])/luchtdruk1)**(R*L/g))
    if oled:
        oled.fill(0)
        oled.text("Luchtdruk", 0, 0)
        oled.text("6tw.py", 0, 16)
        T = "{:.1f}".format(bmp280lst[1]/bmp280lst[2])
        oled.text("Temp  " + T, 0, 30)
        p = "{:.1f}".format(((bmp280lst[0]/bmp280lst[2])/100))
        oled.text("Druk  " + p, 0, 42)
        zstr = "{:.2f}".format(z)
        oled.text("z (m) " + zstr, 0, 54)
        oled.show()
    bmp280lst[0] = 0
    bmp280lst[1] = 0
    bmp280lst[2] = 0

scheduler = Scheduler()

scheduler.add_task(Task("led1", 500, led_1))
scheduler.add_task(Task("led2", 100, led_2))
scheduler.add_task(Task("meting", 5, bmp_280))
scheduler.add_task(Task("scherm", 1000, display))

while True:
    for task in scheduler.tasks:
        if task.should_run():
            task.run()
    time.sleep_ms(1)
