content = open('src/components/practice-universal/PracticeHub.tsx', 'r', encoding='utf-8').read()

# Find and remove the recommended section
start_marker = '        {recommended.length > 0 && ('
end_marker = '        )}'

start_idx = content.find(start_marker)
if start_idx == -1:
    print('Start marker not found')
else:
    # Find the end: look for '        )}' after start_idx
    end_idx = content.find(end_marker, start_idx)
    if end_idx == -1:
        print('End marker not found')
    else:
        end_idx += len(end_marker)
        # Also remove the trailing empty line
        end_idx += 1  # include the newline
        # Check if next char is newline
        if end_idx < len(content) and content[end_idx] == '\n':
            end_idx += 1
        
        new_content = content[:start_idx] + content[end_idx:]
        open('src/components/practice-universal/PracticeHub.tsx', 'w', encoding='utf-8').write(new_content)
        print('Replaced successfully')