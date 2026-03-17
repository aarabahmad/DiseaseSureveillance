import requests
import time
import sys

#wait for server to be ready
print("Waiting for server...")
for i in range(30):
    try:
        response = requests.get("http://localhost:8000/docs", timeout=2)
        if response.status_code == 200:
            print("Server is ready!")
            break
    except:
        time.sleep(2)
        print(".", end="", flush=True)
else:
    print("\nServer failed to start in time.")
    sys.exit(1)

#test translation
payload = {
    "text": "Authorities in Maharashtra reported a Acute Diarrheal Disease outbreak.",
    "location": "Raigad, Maharashtra"
}

try:
    print(f"\nSending request: {payload}")
    res = requests.post("http://localhost:8000/translate", json=payload)
    if res.status_code == 200:
        data = res.json()
        print("\nSuccess!")
        print(f"Target Language: {data.get('target_language')}")
        print(f"Translated Text: {data.get('translated_text')}")
    else:
        print(f"\nFailed: {res.status_code} - {res.text}")
except Exception as e:
    print(f"\nError: {e}")
