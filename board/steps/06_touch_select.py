# 06 터치 선택: 05 + 터치 1번 = 코스피, 2번 = 코스닥 (만질 때마다 새로 받아 표시)
import network
import time
from machine import Pin, SoftI2C
from neopixel import NeoPixel
import ssd1306
try:
    import requests
except ImportError:
    import urequests as requests

# 설정은 main.py 맨 위에서 가져옴 (main.py를 보드에 먼저 저장해 두세요)
from main import SSID, PASSWORD, URLS, TOUCH_PINS



# ---- 값 꺼내기 (03에서 새로 추가) ----
def to_float(value):
    # "2,650.12" 같은 글자를 숫자로: 쉼표와 + 기호를 없애고 float로 바꿈
    return float(str(value).replace(",", "").replace("+", ""))


def parse(data):
    # 응답(dict)에서 (현재가, 전일대비, 등락률, 방향)을 꺼낸다. 방향: 1 상승, -1 하락, 0 보합
    price = to_float(data["closePrice"])
    change = to_float(data["compareToPreviousClosePrice"])
    ratio = to_float(data["fluctuationsRatio"])

    name = ""
    info = data.get("compareToPreviousPrice")
    if isinstance(info, dict):
        name = str(info.get("name", "")).upper()

    if name in ("FALLING", "LOWER_LIMIT"):
        direction = -1
    elif name in ("RISING", "UPPER_LIMIT"):
        direction = 1
    elif change > 0 or ratio > 0:
        direction = 1
    elif change < 0 or ratio < 0:
        direction = -1
    else:
        direction = 0

    # 부호를 방향에 맞춤 (응답이 절댓값으로 올 때 대비)
    if direction < 0:
        change, ratio = -abs(change), -abs(ratio)
    elif direction > 0:
        change, ratio = abs(change), abs(ratio)
    return price, change, ratio, direction


def fetch(name):
    r = requests.get(URLS[name], headers={"User-Agent": "Mozilla/5.0"})
    try:
        data = r.json()
    finally:
        r.close()
    try:
        return parse(data)
    except KeyError as e:
        print("응답에서 키를 찾지 못함:", e)
        print("실제 키 목록:", list(data.keys()))
        raise


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(SSID, PASSWORD)
        for _ in range(20):
            if wlan.isconnected():
                break
            time.sleep(1)
    return wlan


# ---- OLED (04에서 새로 추가) ----
oled = ssd1306.SSD1306_I2C(128, 64, SoftI2C(sda=Pin(21), scl=Pin(22)))


def show(name, price, change, ratio, direction):
    word = "UP" if direction > 0 else ("DOWN" if direction < 0 else "FLAT")
    lines = [name, "{:.2f}".format(price), "{:+.2f}".format(change),
             "{:+.2f}%".format(ratio), word]
    oled.fill(0)                      # 1) 화면을 지우고
    for i, text in enumerate(lines):
        oled.text(text, 0, i * 12, 1)  # 2) 글자를 그리고
    oled.show()                       # 3) 마지막에 반영


# ---- LED 링 (05에서 새로 추가) ----
ring_np = NeoPixel(Pin(14, Pin.OUT), 12)
UP = (60, 0, 0)       # 상승: 빨강
DOWN = (0, 0, 60)     # 하락: 파랑
FLAT = (15, 15, 15)   # 보합


def ring(direction):
    color = UP if direction > 0 else (DOWN if direction < 0 else FLAT)
    for i in range(12):
        ring_np[i] = color    # 값만 정해두고
    ring_np.write()           # 마지막에 반영


# ---- 터치 센서 (06에서 새로 추가) ----


def make_touch():
    # 터치 센서는 디지털 센서: 누르면 value()가 1
    return {n: Pin(p, Pin.IN) for n, p in TOUCH_PINS.items()}


def refresh(name):
    try:
        values = fetch(name)
        show(name, *values)
        ring(values[3])
    except Exception as e:
        print(name, "실패:", e)
        oled.fill(0)
        oled.text("ERROR", 0, 0, 1)
        oled.text(str(e)[:16], 0, 12, 1)
        oled.show()


pads = make_touch()
prev = {n: False for n in pads}
wlan = connect_wifi()
refresh("KOSPI")                         # 처음에는 코스피

while True:
    for n, pad in pads.items():
        touched = pad.value() == 1
        if touched and not prev[n]:      # 만지지 않음 -> 만짐으로 바뀌는 순간에만
            refresh(n)
        prev[n] = touched
    time.sleep_ms(50)
