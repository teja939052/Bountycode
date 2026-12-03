import sys
sys.path.insert(0, 'backend')

with open('backend/app/services/lesson_service.py', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'safe_assessment' in line:
        print(f'Line {i+1}: {repr(line)}')