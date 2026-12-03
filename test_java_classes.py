import sys
sys.path.insert(0, 'backend')
from app.content.curriculum.java_classes import JAVA_CLASSES_LESSONS
print(f'Java lessons: {list(JAVA_CLASSES_LESSONS.keys())}')
for k, v in JAVA_CLASSES_LESSONS.items():
    print(f'  {k}: lesson_id={v.get("lesson_id")}')