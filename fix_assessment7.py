import sys
sys.path.insert(0, 'backend')

with open('backend/app/services/lesson_service.py', encoding='utf-8') as f:
    lines = f.readlines()

# Fix line 381 (index 380): replace dict(list(...)) with just sanitized["assessment"]
lines[380] = '        safe_assessment = sanitized["assessment"]\n'
print(f'Fixed line 381: {lines[380].strip()}')

with open('backend/app/services/lesson_service.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print('Done')