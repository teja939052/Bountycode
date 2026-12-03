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
print("=== Register ===")
status, data = api_post("/api/v1/auth/register", {"email": EMAIL, "password": PASSWORD, "name": "Test User"})
print(f"Register: {status}")

print("=== Login ===")
status, data = api_post("/api/v1/auth/login", {"email": EMAIL, "password": PASSWORD})
print(f"Login: {status}")
token = data.get("token") or data.get("access_token")
print(f"Token: {str(token)[:50]}..." if token else "No token")

# Test 1: Get lesson
print("\n=== Test 1: GET /api/v1/lesson/ct-l01-01 ===")
status, data = api_get(f"/api/v1/lesson/ct-l01-01", token)
print(f"Status: {status}")
if status == 200:
    print(f"Lesson: {data.get('lesson_id')} - {data.get('title')}")
    print(f"Steps: {len(data.get('steps', []))}")
    key_leaks = 0
    for s in data.get('steps', []):
        has_key = any(k in s for k in ('correct_index', 'correct_order', 'answer'))
        if has_key:
            key_leaks += 1
            print(f"  WARNING: {s.get('step_id')} exposes answer key!")
    if key_leaks == 0:
        print("  No answer keys exposed in lesson payload OK")

# Test 2: Start session
print("\n=== Test 2: POST /api/v1/lesson-runtime/session ===")
status, data = api_post("/api/v1/lesson-runtime/session", {"lesson_id": "ct-l01-01", "user_id": EMAIL}, token)
print(f"Status: {status}")
if status == 200:
    print(f"Session: {data}")
    session_id = data.get("session_id") or data.get("id")
else:
    session_id = None

# Test 3: Interact
if session_id:
    print(f"\n=== Test 3: POST /api/v1/lesson-runtime/{session_id}/interact ===")
    status, data = api_post(f"/api/v1/lesson-runtime/{session_id}/interact", {
        "step_id": "ct-l01-01-theory",
        "action": "view",
        "payload": {}
    }, token)
    print(f"Status: {status}")
    print(f"Result: {data}")

    # Test 4: View step
    print(f"\n=== Test 4: GET /api/v1/lesson-runtime/{session_id}/view/ct-l01-01-theory ===")
    status, data = api_get(f"/api/v1/lesson-runtime/{session_id}/view/ct-l01-01-theory", token)
    print(f"Status: {status}")
    print(f"View: {str(data)[:200]}...")

# Test 5: Complete step via lesson endpoint
print("\n=== Test 5: POST /api/v1/lesson/ct-l01-01/complete ===")
status, data = api_post("/api/v1/lesson/ct-l01-01/complete", {
    "user_id": EMAIL,
    "score": 85.0
}, token)
print(f"Status: {status}")
print(f"Result: {data}")

# Test 6: Get progress
print("\n=== Test 6: GET /api/v1/lessons/progress ===")
status, data = api_get("/api/v1/lessons/progress", token)
print(f"Status: {status}")
print(f"Progress: {data}")

print("\n=== All API tests complete ===")