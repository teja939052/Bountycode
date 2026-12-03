import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import get_lesson_dict
lesson = get_lesson_dict('java.classes.objects.01')
print(f'lesson_id: {lesson.get("lesson_id")}')
print(f'title: {lesson.get("title")}')
steps = lesson.get('steps', [])
print(f'Number of steps: {len(steps)}')
for i, step in enumerate(steps[:3]):
    print(f'  Step {i}: type={type(step)}, keys={list(step.keys()) if isinstance(step, dict) else type(step)}')
    if isinstance(step, dict):
        print(f'    step keys: {list(step.keys())[:10]}')
    else:
        print(f'    step value: {step}')