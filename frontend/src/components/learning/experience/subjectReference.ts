export type StudioSubject='aptitude'|'reasoning'|'verbal';
export type ReferenceEntry={name:string;formula:string;description:string;category:string;example?:string};
export const isStudioSubject=(s:string):s is StudioSubject=>['aptitude','reasoning','verbal'].includes(s);
export const STUDIO_SUBJECTS:StudioSubject[]=['aptitude','reasoning','verbal'];
export const SUBJECT_CONFIG={
 aptitude:{title:'Quantitative aptitude',short:'Aptitude',headline:'See the numbers. Find the relationship.',description:'Build fluency with arithmetic, rates, proportions and data interpretation.',sheet:'Formula notebook',cue:'20% of 250',answer:'50',explanation:'One fifth of 250 is 50.'},
 reasoning:{title:'Logical reasoning',short:'Reasoning',headline:'Follow the structure, not the noise.',description:'Recognize patterns, test constraints and draw valid conclusions.',sheet:'Reasoning rules',cue:'3 → 6 → 12 → 24 → ?',answer:'48',explanation:'One valid rule is doubling each term.'},
 verbal:{title:'Verbal ability',short:'Verbal',headline:'Read closely. Choose precisely.',description:'Understand meaning, analyze grammar and reason from written evidence.',sheet:'Language reference',cue:'Each of the books ___ new.',answer:'is',explanation:'Each is singular; the verb agrees with it.'}
} as const;
const e=(category:string,name:string,formula:string,description:string,example?:string):ReferenceEntry=>({category,name,formula,description,example});
export const SUBJECT_REFERENCE:Record<StudioSubject,ReferenceEntry[]>={
 aptitude:[
 e('Number systems','Division identity','a = bq + r; 0 ≤ r < |b|','For integer dividend a and nonzero divisor b, choose the Euclidean remainder.','23 = 5 × 4 + 3'),
 e('Number systems','HCF and LCM','HCF(a,b) × LCM(a,b) = a × b','For positive integers.','HCF(12,18)=6; LCM=36'),
 e('Number systems','Sum of first n natural numbers','n(n+1)/2','For n positive integer.','1+2+…+10=55'),
 e('Percentage','Percentage','Part ÷ whole × 100','Whole must be nonzero.','50 of 250 = 20%'),
 e('Percentage','Percentage change','(New − old) ÷ old × 100','Use original value as base; old must be nonzero.','80 → 100 = 25% increase'),
 e('Percentage','Successive changes','(1+a/100)(1+b/100) − 1','Multiply the resulting fraction by 100 for percentage change; decreases use negatives.','+20%, −20% = −4%'),
 e('Profit and loss','Profit percentage','(SP − CP) ÷ CP × 100','Use cost price as denominator; negative means loss.','CP 200, SP 250 → 25%'),
 e('Profit and loss','Discount','(MP − SP) ÷ MP × 100','Use marked price as denominator.','MP 500, SP 400 → 20%'),
 e('Ratio and average','Proportional share','Total × a/(a+b)','For a two-part positive ratio a:b.','60 split 2:3 → 24 and 36'),
 e('Ratio and average','Arithmetic mean','Sum of values ÷ count','Each value receives equal weight.','2, 4, 9 → 5'),
 e('Ratio and average','Weighted mean','Σ(wᵢxᵢ) ÷ Σwᵢ','Use nonnegative weights with positive total weight.','3 at 40, 2 at 50 → 44'),
 e('Mixtures','Alligation','(high − mean):(mean − low)','Ratio of low-price to high-price amounts; mean lies between prices.','₹20 and ₹50 mixed to ₹30 → 2:1'),
 e('Interest','Simple interest','SI = P × r × t / 100','Annual rate r percent, time t years.','1000 × 5 × 2 / 100 = 100'),
 e('Interest','Compound amount','A = P(1+r/(100m))^(mt)','m equal compounding periods per year; fixed annual rate, no deposits. CI=A−P.','1000 at 10%, annually for 2 years → 1210'),
 e('Time and work','Work rate','Rate = 1/time','Measure total work as one; use same time units.','6 days → 1/6 work per day'),
 e('Time and work','Combined work','T = 1/(1/A + 1/B)','Independent constant positive rates; subtract leak/drain rates where appropriate.','A=6, B=12 → 4 days'),
 e('Speed and distance','Speed','v = d/t','Use consistent distance and time units.','150 km in 3 h → 50 km/h'),
 e('Speed and distance','Relative speed','Opposite: v₁+v₂; same: |v₁−v₂|','For straight-line motion; use positive speed magnitudes.','60 and 40 opposite → 100 km/h'),
 e('Speed and distance','Equal-distance average speed','2uv/(u+v)','For equal distances at positive speeds u and v.','30 and 60 → 40 km/h'),
 e('Speed and distance','Boats and streams','Downstream u+v; upstream u−v','u is still-water speed, v is current; upstream requires u>v.','u=10, v=2 → 12 and 8'),
 e('Counting and probability','Permutations','nPr = n!/(n−r)!','Distinct objects, no repetition, 0≤r≤n; order matters.','5P2=20'),
 e('Counting and probability','Combinations','nCr = n!/[r!(n−r)!]','Distinct objects, no repetition, order does not matter.','5C2=10'),
 e('Counting and probability','Probability','P(E)=favorable / total','For equally likely outcomes.','Fair die, even → 3/6'),
 e('Counting and probability','Complement','P(not E)=1−P(E)','Useful for at least one event.','P(no success)=0.2 → at least one=0.8'),
 e('Counting and probability','Independent events','P(A∩B)=P(A)P(B)','Only for independent events.','Two fair heads → 1/4'),
 e('Geometry','Circle','A=πr²; C=2πr','r is radius.','r=3 → area 9π'),
 e('Geometry','Triangle','A=bh/2','h is perpendicular height to base b.','b=8,h=5 → 20'),
 e('Geometry','Right triangle','a²+b²=c²','c is the hypotenuse.','3,4 → hypotenuse 5'),
 e('Geometry','Cylinder volume','V=πr²h','Right circular cylinder.','r=2,h=5 → 20π'),
 e('Algebra','Quadratic roots','x=(-b ± √(b²−4ac))/(2a)','For ax²+bx+c=0, a≠0; real roots require discriminant ≥0.','x²−5x+6=0 → 2,3'),
 e('Data interpretation','Percentage point change','New percentage − old percentage','Different from relative percentage change.','40% → 50% = 10 percentage points')
 ],
 reasoning:[
 e('Series','Check differences','Δ = next − previous','Try constant differences, second differences or repeated ratios before guessing.','2,5,8,11 → +3'),
 e('Series','Alternating patterns','Separate odd and even positions','Confirm each subsequence against all given terms.','2,10,4,20,6,30'),
 e('Directions','Coordinate trace','East +x, North +y','Sum movements; use signs and distance consistently.','3 east, 4 north → distance 5'),
 e('Directions','Turns','Left/right relative to current heading','Update facing before the next move.','North → right → East'),
 e('Syllogisms','Universal inclusion','All A are B ⇒ A ⊆ B','Do not reverse the implication. Universal claims alone do not establish existence.','All cats mammals; not all mammals cats'),
 e('Syllogisms','Existence','Some A are B ⇒ A∩B is nonempty','This implies some B are A, but not all.'),
 e('Syllogisms','Disjoint sets','No A are B ⇒ A∩B = ∅','Symmetric exclusion; do not infer unrelated sets.'),
 e('Ordering','Rank from opposite end','Opposite rank = N − rank + 1','For one ordered line of N distinct positions.','7th of 25 → 19th from other end'),
 e('Seating','Relative constraints','Fix one reference seat in a circle','Track adjacency and facing direction; do not assume a unique solution until checked.'),
 e('Blood relations','Family graph','Represent people and parent/partner links','Resolve pronouns and generation before assigning relation.'),
 e('Coding-decoding','Compare symbol correspondence','Map known symbols before applying a rule','Check repeated characters and multiple examples; avoid assuming a unique encoding.'),
 e('Data sufficiency','Test each statement alone','S1 alone; S2 alone; together','Decide whether a unique answer is possible, not merely whether some information is useful.'),
 e('Logical deduction','Necessary vs sufficient','A ⇒ B does not imply B ⇒ A','A sufficient condition guarantees B, not the reverse.'),
 e('Logical deduction','Contrapositive','A ⇒ B is equivalent to not B ⇒ not A','Do not confuse with the inverse.'),
 e('Calendars','Weekday offset','Days elapsed mod 7','Count leap years and month lengths correctly.','10 days after Monday → Thursday')
 ],
 verbal:[
 e('Grammar','Subject–verb agreement','Singular subject → singular finite verb','In simple present, third person singular takes the matching form.','Each of the books is new.'),
 e('Grammar','Pronoun agreement','Match referent and number','Avoid unclear antecedents; singular they is valid in modern English.'),
 e('Grammar','Parallel structure','Use matching grammatical forms','Items joined in a list should have comparable construction.','reading, writing and speaking'),
 e('Grammar','Articles','a/an before sound; the for specific reference','Choose a/an by pronunciation, not spelling.','an hour; a university'),
 e('Grammar','Tense consistency','Keep the time relationship explicit','Change tense only when temporal meaning requires it.'),
 e('Grammar','Modifiers','Place modifier near its target','Avoid dangling or misplaced modifiers.'),
 e('Grammar','Comparisons','Compare like with like','Make the second comparison term explicit if needed.'),
 e('Vocabulary','Context clues','Use contrast, definition or example cues','Verify proposed meaning in the entire sentence.'),
 e('Comprehension','Main idea','Repeated topic + author’s central claim','Distinguish main idea from supporting evidence.'),
 e('Comprehension','Inference','Evidence + logically supported implication','Do not import outside assumptions.'),
 e('Comprehension','Author tone','Inspect word choice and evaluative phrases','Distinguish neutral, critical and supportive language using text.'),
 e('Sentence ordering','Para jumbles','Topic introduction → support → conclusion','Track pronouns, connectors and chronological references.'),
 e('Sentence ordering','Coherence','Connect known information to new information','Check each transition before deciding the order.'),
 e('Verbal reasoning','Assumption','Unstated premise needed for conclusion','Negate the proposed assumption and test whether the reasoning fails.'),
 e('Verbal reasoning','Strengthen / weaken','Change support for the conclusion','Choose relevant evidence, not merely true unrelated statements.')
 ]
};
