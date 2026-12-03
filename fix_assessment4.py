import sys
sys.path.insert(0, 'backend')

with open('backend/app/services/lesson_service.py', encoding='utf-8') as f:
    lines = f.readlines()

# Fix line 382 (index 381): safe_assessment = dict(list(sanitized["assessment"]))
# The assessment in the lesson dict is a list of question dicts, not a dict.
# We need to strip "correct_index" and "answer" keys from each question dict.
for i, line in enumerate(lines):
    if 'safe_assessment = dict(list(sanitized["assessment"]))' in line:
        lines[i] = '        safe_assessment = sanitized["assessment"]\n'
        print(f'Fixed line {i+1}: {lines[i].strip()}')
    elif 'safe_assessment = dict(list(sanitized["assessment"]))' in line:
        lines[i] = '        safe_assessment = sanitized["assessment"]\n'
        print(f'Fixed line {i+1}: {lines[i].strip()}')
    elif 'for q in safe_assessment.get("questions", []):' in line:
        lines[i] = '        for q in safe_assessment:\n'
        print(f'Fixed line {i+1}: {lines[i].strip()}')

with open('backend/app/services/lesson_service.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print('Done')