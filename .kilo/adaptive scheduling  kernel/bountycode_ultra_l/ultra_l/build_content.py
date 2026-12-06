import json
from pathlib import Path
R=Path(__file__).parent
# Each row: canonical planning key, scenario, answer, hints, explanation. Original placement-style, not company-attributed.
rows=[
('c.001','A header declares int total(void); both main.c and total.c include it. Only total.c defines total. Is this a duplicate definition?','no','Distinguish declaration from definition.','The header has no function body.','Multiple compatible declarations are allowed; a single external definition supplies the implementation.'),
('c.005','On a system with 32-bit int and 8-bit unsigned char, unsigned char a=250,b=10; what is the value of a+b before assignment?','260','Consider integer promotion.','int can represent every unsigned char value.','Both operands promote to int, so the sum is 260, not 4.'),
('cpp.001','int x=4; int &r=x; r=9; what is x?','9','A reference aliases an object.','Assignment through r modifies x.','A reference is not a separate integer copy.'),
('cpp.002','Given const int x=4, can int& r=x bind legally?','no','Would r permit mutation?','A non-const lvalue reference cannot bind to a const int.','Use const int& to observe the object without enabling mutation.'),
('ct.003','A service receives 100000 records, each with a unique ID. Is comparing every pair a sensible way to check whether an ID exists repeatedly?','no','Estimate the number of comparisons.','A hash set can track seen IDs in one scan.','Quadratic pair comparisons are unnecessary for membership; hashing is expected linear time.'),
('ct.004','A receipt application must parse, validate and total purchases. Which should happen before totaling: validation or formatting?','validation','Invalid prices could change totals.','Formatting affects presentation, not correctness.','Validate data before calculating totals, and format the resulting output afterwards.'),
('dsa.006','Array [4,-2,7,1]. Define P[0]=0 and P[i+1]=P[i]+a[i]. What is P[3]-P[1]?','5','This represents a half-open range.','Add indices 1 and 2.','The range [1,3) contains -2 and 7, giving 5.'),
('dsa.007','A zero array has length 5. Add 3 to indices 1 through 3 inclusive. What difference-array value at index 4 cancels the update?','-3','The effect must stop after index 3.','Subtract the increment at r+1.','A prefix scan carries the +3 from index 1 until the -3 at index 4.'),
('java.005','String a=new String("hi"); String b=new String("hi"); what does a.equals(b) return?','true','equals is a content comparison for String.','Both objects contain the same characters.','String.equals compares contents; == compares reference identity.'),
('java.006','For repeated append operations in one thread, which mutable class is generally suitable: String or StringBuilder?','stringbuilder','String is immutable.','Choose the class with append on a mutable buffer.','StringBuilder can accumulate text without repeatedly constructing immutable intermediate strings.'),
('python.001','a=[1,2]; b=a; b.append(3); what is len(a)?','3','Both names reference the same list.','append mutates the existing object.','Assignment does not copy the list.'),
('python.004','For s="ABCDE", what is s[1:4:2]?','BD','Start at index 1 and stop before 4.','Visit indices 1 and 3.','The selected characters are B and D.'),
('pseudocode.003','Using nonnegative integer division, evaluate (17 DIV 5)*5 + (17 MOD 5).','17','The quotient is 3.','The remainder is 2.','The division identity reconstructs the original dividend.'),
('pseudocode.008','FOR i=0 TO 3 inclusive: FOR j=0 TO i inclusive: count=count+1. Starting count=0, what is count?','10','Count iterations for each outer index.','Add 1+2+3+4.','The triangular iteration count is 10.'),
('cn.005','A host sends IPv4 traffic to a different subnet. Does it normally ARP for the remote host or its local gateway?','gateway','ARP resolves a local link address.','The next hop is the router.','The Ethernet destination is the gateway MAC, while the IP destination remains the remote host.'),
('cn.008','How many total IPv4 addresses are in a /28 block?','16','IPv4 has 32 bits.','Four bits vary.','2^4 = 16 total addresses, not necessarily 16 assignable host addresses.'),
('dbms.003','An order references customer 42, which does not exist. With an enforced foreign key and non-null customer_id, should the insert succeed?','no','Check referential integrity.','The referenced key must exist.','The foreign key rejects an orphan order.'),
('dbms.004','In enrollment(student_id, course_id, course_title), course_id determines course_title. Does changing a title in one enrollment row risk inconsistency?','yes','The same course occurs in many rows.','The title depends on course_id alone.','Repeated title storage creates update anomalies; separate course information.'),
('git_se.002','You edit a tracked file after git add. Does a plain git commit include the newer unstaged edit?','no','A commit records the index.','The later edit is only in the working tree.','Stage the newer change if it should be included.'),
('git_se.007','Two branches change the same line differently and Git reports a conflict. After editing the resolved file, what command stages the resolution?','git add','Mark the resolved path in the index.','Use the same staging command as usual.','git add <path> stages the resolved content; then finish the merge or rebase.'),
('os.005','FCFS jobs A and B arrive at time 0 in that order, with bursts 7 and 2. What is B waiting time?','7','Nonpreemptive FCFS runs A first.','B begins at time 7.','Waiting time is start minus arrival, 7.'),
('os.007','Round robin has quantum 2. A and B arrive at time 0, queue A,B, bursts 5 and 1. Ignoring overhead, when does B finish?','3','A runs first for two units.','B then needs one unit.','B runs from time 2 to 3.'),
('quant.007','A price rises by 25% then falls by 20%. What is the net percentage change? Enter signed number.','0','Use multiplicative factors.','1.25 × 0.8 = 1.','The original price is restored.'),
('quant.008','An item costs 480 and sells for 600. What is the profit percentage on cost?','25','Profit is selling price minus cost.','Divide 120 by 480 and multiply by 100.','Profit percentage on cost is 25.'),
('reasoning.006','Walk 4 units east, 3 north, 4 west. How far are you from the start?','3','East and west cancel.','Only northward displacement remains.','The final position is (0,3).'),
('reasoning.008','In a group of 30 with no ties, Mira is 8th from the top. What rank is she from the bottom?','23','The ranks include Mira twice.','Use total - top rank + 1.','30-8+1=23.'),
('sql.003','A column v contains NULL. Does WHERE v = NULL select that row in standard SQL?','no','NULL is unknown, not an ordinary value.','Use IS NULL.','Equality with NULL is UNKNOWN, and WHERE keeps only TRUE.'),
('sql.008','Which clause filters groups after aggregation: WHERE or HAVING?','having','WHERE filters input rows.','The grouped aggregate already exists at this stage.','HAVING filters grouped results.'),
('verbal.001','Choose the verb: Each of the reports (is/are) complete.','is','The subject is Each.','The plural noun is inside a modifying phrase.','Each is singular in this construction.'),
('verbal.007','Complete the parallel list: She enjoys reading, writing and (to code/coding).','coding','Match the grammatical forms.','Reading and writing are gerunds.','Coding maintains the parallel structure.'),
('interview.007','An interviewer asks for a duplicate detector. Before selecting an algorithm, should you clarify whether input can be modified?','yes','Sorting may mutate the input.','The constraint changes viable approaches.','Ask about mutability, input bounds and expected output before choosing an implementation.'),
('interview.002','A resume says performance improved by 50%, but you never measured it. Should you present that number as a measured result?','no','Distinguish evidence from impressions.','Use a verified benchmark or qualitative description.','Unmeasured numerical claims misrepresent evidence.')]
cat={x['planning_id']:x for x in json.load(open(R/'content/catalog.json'))}
public=[]; private={}
for n,(key,q,a,h1,h2,e) in enumerate(rows,1):
 pid='plan.'+key; assert pid in cat
 id=f'l.practice.{n:03}'
 public.append(dict(id=id,planning_id=pid,topic=cat[pid]['topic'],domain=cat[pid]['domain'],prompt=q,trust_status='UNVERIFIED',publication_status='UNPUBLISHED',canonical_skill_id=None,attribution='original placement-style; no company claim'))
 private[id]=dict(answer=a,hints=[h1,h2],explanation=e)
(R/'content/practice.json').write_text(json.dumps(public,indent=2));(R/'content/keys.private.json').write_text(json.dumps(private,indent=2))
