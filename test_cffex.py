import requests
import json

base_url = "https://futsseapi.eastmoney.com/list/variety/option/221/"
params = {
    "field": "dm,p,xqj",
    "orderBy": "dm",
    "sort": "asc",
    "pageSize": 10,
    "pageIndex": 0,
    "variety": 1
}
headers = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://quote.eastmoney.com/"
}

print(f"URL: {base_url}")
print(f"Params: {params}")

resp = requests.get(base_url, params=params, headers=headers)
print(f"Status: {resp.status_code}")
try:
    print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
except:
    print(resp.text)
