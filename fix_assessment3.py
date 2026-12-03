import sys
sys.path.insert(0, 'backend')

with open('backend/app/services/lesson_service.py', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'safe_assessment = dict(list(sanitized["assessment"]))' in line:
        lines[i] = '        safe_assessment = sanitized["assessment"]\n'
        print(f'Fixed line {i+1}')
    elif 'safe_assessment = list(sanitized["assessment"])' in line:
        lines[i] = '        safe_assessment = sanitized["assessment"]\n'
        print(f'Fixed line {i+1}')

with open('backend/app/services/lesson_service.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print('Done')