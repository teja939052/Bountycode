import sys
sys.path.insert(0, 'backend')

# Find and fix the issue in lesson_service.py
with open('backend/app/services/lesson_service.py', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'sanitized["assessment"]' in line:
        print(f'Line {i+1}: {line}', end='')
        # Fix: change dict(sanitized["assessment"]) to list comprehension
        lines[i] = line.replace(
            'sanitized["assessment"])',
            'list(sanitized["assessment"])'
        )

with open('backend/app/services/lesson_service.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print('Fixed sanitized["assessment"] -> list(sanitized["assessment"])')