import json, os
PKG_DIR = "app/content/lesson_packages"
files = sorted([f for f in os.listdir(PKG_DIR) if f.endswith(".json")])
for f in files[:10]:
    with open(os.path.join(PKG_DIR, f)) as fh:
        data = json.load(fh)
    for act in data.get("activities", []):
        if act.get("widget_id") == "numerical_entry" and act.get("scored"):
            print(f'{data["lesson_id"]}.{act["id"]}: scored={act.get("scored")}, assessment_ref={act.get("assessment_ref")}')
