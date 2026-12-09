# 1단계: 네이버 지수 주소 호출 후 응답 원문 확인 (코스피, 코스닥)
import network
import time

try:
    import requests
except ImportError:
    import urequests as requests

# 설정은 main.py 맨 위에서 가져옴 (main.py를 보드에 먼저 저장해 두세요)
from main import SSID, PASSWORD, URLS

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

for i in range(20):
    if wlan.isconnected():
        break
    time.sleep(1)

if not wlan.isconnected():
    print("Wi-Fi 연결 실패", wlan.status())
else:
    print("Wi-Fi 연결 성공", wlan.ifconfig())
    for name, url in URLS.items():
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
            print("[", name, "] 상태 코드:", r.status_code)
            print(r.text[:800])   # 앞부분만 출력 (메모리 절약)
            r.close()
        except MemoryError:
            print("[", name, "] 메모리 부족: 응답이 너무 큼")
        except Exception as e:
            print("[", name, "] 요청 실패:", e)
        print("------")
