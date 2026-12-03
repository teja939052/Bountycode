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

# Test all lessons
lessons_to_test = [
    "c.fundamentals.intro.01",
    "c.control_flow.if_else.01",
    "c.loops.for.02",
    "c.loops.while.02",
    "c.functions.intro.02",
    "c.functions.pass_by_value.02",
    "c.arrays.declaration.02",
    "c.arrays.multidimensional.02",
    "c.pointers.intro.02",
    "c.pointers.arithmetic.02",
    "c.structs.definition.02",
    "c.structs.fileio.01",
    "cpp.fundamentals.intro.01",
    "cpp.functions.intro.01",
    "cpp.classes.objects.01",
    "cpp.constructors.destructors.01",
    "cpp.inheritance.intro.01",
    "cpp.inheritance.virtual.01",
    "cpp.templates.intro.01",
    "cpp.stl.vector.01",
    "python.basics.intro.01",
    "python.control_flow.if_else.01",
    "python.collections.lists.01",
    "python.collections.dicts.01",
    "python.oop.classes.01",
    "python.oop.inheritance.01",
    "java.fundamentals.intro.01",
    "java.classes.objects.01",
    "java.constructors.01",
]

for slug in lessons_to_test:
    status, data = api_get(f"/api/v1/lesson/{slug}", token)
    status_str = "OK" if status == 200 else f"FAIL({status})"
    title = data.get("title", "ERROR") if status == 200 else str(data.get("detail", ""))
    print(f"{slug} -> {status_str} - {title}")