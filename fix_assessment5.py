import sys
sys.path.insert(0, 'backend')

with open('backend/app/services/lesson_service.py', encoding='utf-8') as f:
    lines = f.readlines()

# Fix line 381 (index 380): safe_assessment = dict(list(sanitized["assessment"]))
# The assessment field is already a list of dicts, not a dict.
# We need: safe_assessment = sanitized["assessment"]
# Then iterate over it directly: for q in safe_assessment:

for i, line in enumerate(lines):
    if 'safe_assessment = dict(list(sanitized["assessment"]))' in line:
        lines[i] = '        safe_assessment = sanitized["assessment"]\n'
        print(f'Fixed line {i+1}: {lines[i].strip()}')

with open('backend/app/services/lesson_service.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print('Done')