import json
import urllib.request
import time

BASE = "http://127.0.0.1:8000"
EMAIL = f"test_{int(time.time())}@example.com"
PASSWORD = "TestPass123!"

def api_get(path, token=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE}{path}", headers=headers)
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())

def api_post(path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(data).encode() if data else None,
        headers=headers
    )
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())

# Register and login
status, data = api_post("/api/v1/auth/register", {"email": EMAIL, "password": PASSWORD, "name": "Test User"})
print(f"Register: {status}")
status, data = api_post("/api/v1/auth/login", {"email": EMAIL, "password": PASSWORD})
print(f"Login: {status}")
token = data.get("token") or data.get("access_token")
print(f"Token: {str(token)[:50]}..." if token else "No token")

# Test Java constructors lesson
print("\n=== Test: GET /api/v1/lesson/java.constructors.01 ===")
status, data = api_get("/api/v1/lesson/java.constructors.01", token)
print(f"Status: {status}")
if status == 200:
    print(f"Lesson: {data.get('lesson_id')} - {data.get('title')}")
    print(f"Steps: {len(data.get('steps', []))}")
    key_leaks = sum(1 for s in data.get('steps', []) if any(k in s for k in ('correct_index', 'correct_order', 'answer')))
    print(f"Answer keys exposed: {key_leaks}")

# Test Java classes objects lesson
print("\n=== Test: GET /api/v1/lesson/java.classes.objects.01 ===")
status, data = api_get("/api/v1/lesson/java.classes.objects.01", token)
print(f"Status: {status}")
if status == 200:
    print(f"Lesson: {data.get('lesson_id')} - {data.get('title')}")
    print(f"Steps: {len(data.get('steps', []))}")
    key_leaks = sum(1 for s in data.get('steps', []) if any(k in s for k in ('correct_index', 'correct_order', 'answer')))
    print(f"Answer keys exposed: {key_leaks}")

print("\n=== Java lessons test complete ===")