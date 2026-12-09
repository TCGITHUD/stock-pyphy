# 터치 센서 확인: 센서를 누르면 누른 번호가 나옵니다 (디지털 센서: 누르면 1)
from machine import Pin
from time import sleep

TOUCH = {1: 33, 2: 32, 3: 35, 4: 34}   # 매뉴얼 기준 터치 1~4번 핀
pads = {n: Pin(p, Pin.IN) for n, p in TOUCH.items()}

while True:
    for n, pad in pads.items():
        if pad.value():
            print(n, "번 터치")
    sleep(0.1)
