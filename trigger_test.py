import time
import serial

from exp_util import SerialPortTriggers



spt = SerialPortTriggers(port="COM4", duration=0.005)

for i in range(100):
    spt.trigger(i+1)
    print(i+1)
    time.sleep(0.5)
