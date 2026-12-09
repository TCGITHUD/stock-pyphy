# 03 값 추출: 네이버 응답에서 현재가·등락·등락률을 꺼내 쉘에 출력
import network
import time

try:
    import requests
except ImportError:
    import urequests as requests

# 설정은 main.py 맨 위에서 가져옴 (main.py를 보드에 먼저 저장해 두세요)
from main import SSID, PASSWORD, URLS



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


wlan = connect_wifi()
print("Wi-Fi", wlan.isconnected(), wlan.ifconfig())

for name in URLS:
    try:
        price, change, ratio, direction = fetch(name)
        print(name, price, "{:+.2f}".format(change), "{:+.2f}%".format(ratio), direction)
    except Exception as e:
        print(name, "실패:", e)
