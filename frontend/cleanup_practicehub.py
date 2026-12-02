content = open('src/components/practice-universal/PracticeHub.tsx', 'r', encoding='utf-8').read()

# Remove 'recommended: any[] = [];' declaration
old1 = '  const [recommended: any[]] = [];\n'
if old1 in content:
    content = content.replace(old1, '', 1)
    print('Removed recommended declaration')
else:
    print('recommended declaration not found (already removed)')

# Remove Bot import if no longer used
if 'Bot' not in content.replace('Bot size', ''):
    old2 = 'import { Search, Clock, BookOpen, Bot, Sparkles, ArrowRight, Play, RotateCcw } from "lucide-react";'
    new2 = 'import { Search, Clock, BookOpen, Sparkles, ArrowRight, Play, RotateCcw } from "lucide-react";'
    if old2 in content:
        content = content.replace(old2, new2, 1)
        print('Removed Bot import')
    else:
        print('Bot import line not found')
else:
    print('Bot still used')

open('src/components/practice-universal/PracticeHub.tsx', 'w', encoding='utf-8').write(content)
print('Done')
