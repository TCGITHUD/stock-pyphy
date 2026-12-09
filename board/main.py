# 파이파이 키트 코스피·코스닥 표시기 (MicroPython, ESP32)
# 터치 1번 = 코스피, 터치 2번 = 코스닥 / OLED에 정보, LED 링에 상승(빨강)·하락(파랑)
import network
import time
from machine import Pin, SoftI2C
from neopixel import NeoPixel
import ssd1306

try:
    import requests
except ImportError:
    import urequests as requests

# ===== 설정 (여기만 고치면 됩니다) =====
SSID = "와이파이이름"
PASSWORD = "비밀번호"

URLS = {
    "KOSPI": "https://m.stock.naver.com/api/index/KOSPI/basic",
    "KOSDAQ": "https://m.stock.naver.com/api/index/KOSDAQ/basic",
}
TOUCH_PINS = {"KOSPI": 33, "KOSDAQ": 32}  # 매뉴얼: 터치1=33, 터치2=32 (누르면 1)
REFRESH_MS = 1 * 1000    # 같은 시장은 1초 안에는 다시 받지 않음
RETRY_MS = 2 * 1000      # 실패하면 2초 뒤 재시도

UP = (60, 0, 0)       # 상승: 빨강
DOWN = (0, 0, 60)     # 하락: 파랑
FLAT = (15, 15, 15)   # 보합: 약한 흰색
OFF = (0, 0, 0)
# =====================================

ring_np = NeoPixel(Pin(14, Pin.OUT), 12)
oled = ssd1306.SSD1306_I2C(128, 64, SoftI2C(sda=Pin(21), scl=Pin(22)))
board_led = Pin(2, Pin.OUT)


def ring(color):
    for i in range(12):
        ring_np[i] = color
    ring_np.write()


def show(lines):
    oled.fill(0)
    for i, text in enumerate(lines):
        oled.text(text, 0, 2 + i * 10, 1)
    oled.show()


def to_float(value):
    return float(str(value).replace(",", "").replace("+", ""))


def parse(data):
    """응답(dict)에서 (현재가, 전일대비, 등락률, 방향)을 꺼낸다. 방향: 1 상승, -1 하락, 0 보합."""
    price = to_float(data["closePrice"])
    change = to_float(data["compareToPreviousClosePrice"])
    ratio = to_float(data["fluctuationsRatio"])

    name = ""
    cmp_info = data.get("compareToPreviousPrice")
    if isinstance(cmp_info, dict):
        name = str(cmp_info.get("name", "")).upper()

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
        change = -abs(change)
        ratio = -abs(ratio)
    elif direction > 0:
        change = abs(change)
        ratio = abs(ratio)
    return price, change, ratio, direction


fetch_count = 0


def lines_for(name, price, change, ratio, direction):
    word = "UP" if direction > 0 else ("DOWN" if direction < 0 else "FLAT")
    word += " n=" + str(fetch_count)
    return [
        name,
        "{:.2f}".format(price),
        "{:+.2f}".format(change),
        "{:+.2f}%".format(ratio),
        word,
        "1:KOSPI 2:KOSDAQ",
    ]


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        show(["WiFi...", SSID[:16]])
        wlan.connect(SSID, PASSWORD)
        for _ in range(20):
            if wlan.isconnected():
                break
            time.sleep(1)
    return wlan


def fetch(name):
    r = requests.get(URLS[name], headers={"User-Agent": "Mozilla/5.0"})
    try:
        data = r.json()
    finally:
        r.close()
    print("받음", name, "시각:", data.get("localTradedAt"), "상태:", data.get("marketStatus"), "가격:", data.get("closePrice"))
    try:
        return parse(data)
    except KeyError:
        print("실제 응답 키 목록:", list(data.keys()))   # 키 이름이 다를 때 확인용
        raise


def error_screen(title, detail=""):
    ring(OFF)
    show(["ERROR", title[:16], detail[:16]])


def make_touch():
    # 터치 센서는 디지털 센서: 누르면 value()가 1
    return {n: Pin(p, Pin.IN) for n, p in TOUCH_PINS.items()}


def main():
    pads = make_touch()
    prev = {n: False for n in pads}
    wlan = connect_wifi()

    current = "KOSPI"
    cache = {}                  # 이름 -> (결과, 받은 시각)
    last_try = -RETRY_MS
    need_draw = True

    while True:
        # 1) 터치: 만지지 않음 -> 만짐으로 바뀌는 순간에만 선택 변경
        for n, pad in pads.items():
            now_touched = pad.value() == 1
            if now_touched and not prev[n]:
                current = n
                need_draw = True
            prev[n] = now_touched

        # 2) 새로 받아야 하는지 확인
        now = time.ticks_ms()
        entry = cache.get(current)
        stale = entry is None or time.ticks_diff(now, entry[1]) > REFRESH_MS
        can_try = time.ticks_diff(now, last_try) > RETRY_MS

        if stale and (need_draw or can_try) and can_try:
            last_try = now
            try:
                if not wlan.isconnected():
                    wlan = connect_wifi()
                if not wlan.isconnected():
                    raise OSError("no wifi")
                board_led.value(1)
                cache[current] = (fetch(current), time.ticks_ms())
                global fetch_count
                fetch_count += 1
                board_led.value(0)
                need_draw = True
            except KeyError as e:
                board_led.value(0)
                error_screen("KEY", str(e))
                print("응답 키를 찾지 못함:", e)
            except MemoryError:
                board_led.value(0)
                error_screen("MEMORY")
            except Exception as e:
                board_led.value(0)
                error_screen("NET", str(e))
                print("오류:", e)

        # 3) 화면 갱신
        entry = cache.get(current)
        if need_draw and entry is not None:
            price, change, ratio, direction = entry[0]
            show(lines_for(current, price, change, ratio, direction))
            ring(UP if direction > 0 else (DOWN if direction < 0 else FLAT))
            need_draw = False

        time.sleep_ms(50)


if __name__ == "__main__":
    main()
