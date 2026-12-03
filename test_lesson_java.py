import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import get_lesson_dict
lesson = get_lesson_dict('java.classes.objects.01')
print(f'lesson_id: {lesson.get("lesson_id")}')
print(f'title: {lesson.get("title")}')
steps = lesson.get('steps', [])
print(f'Number of steps: {len(steps)}')
for i, step in enumerate(steps[:3]):
    print(f'  Step {i}: type={type(step)}')
    if isinstance(step, dict):
        print(f'    keys: {list(step.keys())[:5]}')
        for k, v in step.items():
            print(f'    {k}: {type(v).__name__} = {repr(v)[:80]}')
    else:
        print(f'    value: {step}')