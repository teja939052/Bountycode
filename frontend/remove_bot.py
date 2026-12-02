content = open('src/components/practice-universal/PracticeHub.tsx', 'r', encoding='utf-8').read()

# Remove Bot import
old = 'import { Search, Clock, BookOpen, Bot, Sparkles, ArrowRight, Play, RotateCcw } from "lucide-react";'
new = 'import { Search, Clock, BookOpen, Sparkles, ArrowRight, Play, RotateCcw } from "lucide-react";'
if old in content:
    content = content.replace(old, new, 1)
    print('Removed Bot import')
else:
    print('Import line not found')

open('src/components/practice-universal/PracticeHub.tsx', 'w', encoding='utf-8').write(content)
print('Done')
