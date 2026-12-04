import unittest,math
from backend.code_practice import EXERCISES,STARTERS
from backend.company_lenses import catalog

def oracle(key,stdin):
    if key=='brackets':
        text=stdin.strip();return 'YES' if text.count('(')==text.count(')') and all(text[:i].count('(')>=text[:i].count(')') for i in range(len(text)+1)) else 'NO'
    data=list(map(int,stdin.split()));n=data[0];a=data[1:]
    if key=='sum':return str(sum(a))
    if key=='max':return str(max(a))
    if key=='reverse':return ' '.join(map(str,reversed(a)))
    if key=='count':return str(a[1:].count(a[0]))
    if key=='binary':return str(a[1:].index(a[0]) if a[0] in a[1:] else -1)
    if key=='pairs':return 'YES' if any(a[i]+a[j]==a[0] for i in range(1,len(a)) for j in range(i+1,len(a))) else 'NO'
    if key=='window':k=a[0];return str(max(sum(a[i:i+k]) for i in range(1,len(a)-k+1)))
    if key=='gcd':return str(math.gcd(n,a[0]))
    if key=='kadane':return str(max(sum(a[i:j]) for i in range(len(a)) for j in range(i+1,len(a)+1)))
    if key=='fib':
        x,y=0,1
        for _ in range(n):x,y=y,x+y
        return str(x)
    if key=='frequency':return str(len(set(a)))
    raise ValueError(key)
class PublicExamples(unittest.TestCase):
    def test_all_examples_against_reference_calculations(self):
        self.assertEqual(set(STARTERS),{'c','cpp','python','java'});self.assertEqual(len(EXERCISES),12)
        for e in EXERCISES:
            for c in e['examples']:self.assertEqual(oracle(e['id'],c['stdin']),c['expected'],(e['id'],c))
    def test_provenance_inventory(self):
        companies=catalog();self.assertEqual(len(companies),20)
        self.assertEqual(sum(bool(c['source']) for c in companies),2)
        for c in companies:
            if c['status']=='research_required':self.assertIsNone(c['source']);self.assertFalse(c['sections'])
