import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import get_lesson_dict

lesson = get_lesson_dict('java.classes.objects.01')
print(f"lesson type: {type(lesson)}")
print(f"lesson keys: {list(lesson.keys())}")

# Try dict(lesson)
try:
    sanitized = dict(lesson)
    print(f"dict(lesson) works! Keys: {list(sanitized.keys())}")
except Exception as e:
    print(f"dict(lesson) FAILED: {type(e).__name__}: {e}")

# Check sections
sections = lesson.get("sections", [])
print(f"sections: {sections}")
print(f"sections type: {type(sections)}")

# Check each section
if isinstance(sections, list):
    for i, section in enumerate(sections):
        print(f"  Section {i}: type={type(section)}, keys={list(section.keys()) if isinstance(section, dict) else type(section)}")