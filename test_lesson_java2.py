import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import get_lesson_dict
lesson = get_lesson_dict('java.classes.objects.01')
sections = lesson.get('sections', [])
print(f'Number of sections: {len(sections)}')
for i, s in enumerate(sections):
    print(f'Section {i}: type={type(s)}')
    if isinstance(s, dict):
        print(f'  keys: {list(s.keys())}')
        for k, v in s.items():
            if isinstance(v, (list, dict)):
                print(f'    {k}: type={type(v).__name__}, len={len(v)}')
                if isinstance(v, list) and len(v) > 0:
                    print(f'    {k}[0]: type={type(v[0]).__name__}, len={len(v[0]) if isinstance(v[0], (list, tuple)) else "N/A"}')
            else:
                print(f'    {k}: {type(v).__name__} = {repr(v)[:80]}')