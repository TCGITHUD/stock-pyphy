# LED 링(NeoPixel 12개, 핀 14) 색 확인: 빨강 -> 파랑 -> 끄기
from machine import Pin
from neopixel import NeoPixel
from time import sleep

np = NeoPixel(Pin(14, Pin.OUT), 12)

def fill(color):
    for i in range(12):
        np[i] = color
    np.write()

fill((60, 0, 0))   # 빨강 (상승), 밝기는 낮게
sleep(2)
fill((0, 0, 60))   # 파랑 (하락)
sleep(2)
fill((0, 0, 0))    # 끄기
print("LED 링 테스트 끝")
