# OLED(SSD1306 128x64, SDA 핀 21, SCL 핀 22) 글자 표시 확인
from machine import Pin, SoftI2C
import ssd1306

i2c = SoftI2C(sda=Pin(21), scl=Pin(22))
display = ssd1306.SSD1306_I2C(128, 64, i2c)

display.fill(0)
display.text("KOSPI", 10, 10, 1)
display.text("2650.12", 10, 30, 1)
display.text("+0.47%", 10, 46, 1)
display.show()
print("OLED 테스트 끝")
