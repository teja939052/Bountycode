import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import LESSON_REGISTRY, get_lesson_dict
java_keys = [k for k in LESSON_REGISTRY.keys() if 'java' in k]
print(f'Java lessons in registry: {len(java_keys)}')
for k in sorted(java_keys):
    lesson = LESSON_REGISTRY[k]
    print(f'  {k}: {lesson.get("lesson_id")} - {lesson.get("title")}')
print(f'Total lessons in registry: {len(LESSON_REGISTRY)}')
# Test direct lookup
for k in java_keys:
    lesson = get_lesson_dict(k)
    print(f'get_lesson_dict({k}): {lesson is not None}')