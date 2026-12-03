import sys
sys.path.insert(0, 'backend')

with open('backend/app/services/lesson_service.py', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'safe_assessment = list(sanitized["assessment"])' in line:
        print(f'Line {i+1}: {repr(line)}')
        lines[i] = line.replace(
            'safe_assessment = list(sanitized["assessment"])',
            'safe_assessment = list(sanitized["assessment"])'
        )

with open('backend/app/services/lesson_service.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print('Done')