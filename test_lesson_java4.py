import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import get_lesson_dict
lesson = get_lesson_dict('java.classes.objects.01')
print(f'lesson_id: {lesson.get("lesson_id")}')
print(f'title: {lesson.get("title")}')
# Check sections
sections = lesson.get("sections")
print(f'sections type: {type(sections)}, value: {sections}')
# Check interactive_practice
ip = lesson.get("interactive_practice")
print(f'interactive_practice type: {type(ip)}, len: {len(ip) if ip else 0}')
for i, p in enumerate(ip or []):
    print(f'  Practice {i}: type={type(p)}, keys={list(p.keys()) if isinstance(p, dict) else type(p)}')
    if isinstance(p, dict):
        for k, v in p.items():
            print(f'    {k}: {type(v).__name__} = {repr(v)[:60]}')