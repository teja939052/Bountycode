import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import get_lesson_dict

lesson = get_lesson_dict('java.classes.objects.01')
print(f"lesson type: {type(lesson)}")
print(f"lesson keys: {list(lesson.keys())}")

# Try dict(lesson)
try:
    sanitized = dict(lesson)
    print(f"dict(lesson) works! Keys: {list(sanitized.keys())[:10]}")
except Exception as e:
    print(f"dict(lesson) FAILED: {type(e).__name__}: {e}")

# Check each section
sections = lesson.get("sections", [])
print(f"sections: {sections}")
print(f"sections type: {type(sections)}")

# Check each exercise
exercises = lesson.get("interactive_practice", [])
print(f"exercises type: {type(exercises)}, len: {len(exercises)}")
for i, ex in enumerate(exercises):
    print(f"  Exercise {i}: type={type(ex)}, keys={list(ex.keys()) if isinstance(ex, dict) else type(ex)}")
    if isinstance(ex, dict):
        for k, v in ex.items():
            print(f"    {k}: {type(v).__name__} = {repr(v)[:60]}")