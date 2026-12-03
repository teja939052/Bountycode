import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.registry import get_lesson_dict
lesson = get_lesson_dict('java.classes.objects.01')
print(f'lesson_id: {lesson.get("lesson_id")}')
print(f'title: {lesson.get("title")}')
print(f'All keys: {list(lesson.keys())}')
print(f'sections: {lesson.get("sections")}')
print(f'interactive_practice: {lesson.get("interactive_practice")}')
print(f'assessment: {lesson.get("assessment")}')