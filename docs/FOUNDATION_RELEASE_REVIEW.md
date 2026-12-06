# Foundation release review — variables and assignment

**Status: PENDING HUMAN REVIEW. Not a release authorization.** Private operator material: includes grading keys. Do not serve to learners. This is a limited foundation path, not the full curriculum. All candidate programs were locally executed against the stored expected outputs (12/12); no employer-specific claims. The lesson approval module was locally checked against its exact committed blob with 14 conditions. Full CI and PostgreSQL journey remain unverified.

Source lesson blob: `1a9100edcbb63ac0ccfae455b548e4ed1339d898`; question bank blob: `1f3fc82d0a4c9ceb088ebc799368688e0128b0a3`. Each hash below binds the exact canonical JSON payload. An actual reviewer must check teaching accuracy, difficulty, transfer coverage, distinct assessment items, hints, answer-key clarity and browser rendering before approving. No item is pre-approved.

## Lessons (six existing source items)

### Literal versus variable

ID: `kinetic.beginner.state.01.v1` · Version 1.0.0 · 5 min · Skill `coding.variables`

Source SHA-256: `7f4a13bdc3d543c7e8e1f7eededb358d08c6ecc3c7b90c8a6e20235080ee65b6`

A literal writes a concrete value directly in source code, such as 7 or "hello". A variable is a named binding that lets later instructions refer to a value. The exact storage model varies by language, but reading and assigning names is a common mental model.

**Worked example:** score = 7; bonus = 3; total = score + bonus

7 and 3 are integer literals. score and bonus are names. total receives the calculated value 10.

**Guided question:** Which token is an integer literal?

Options: 1. score | 2. total | 3. 7 | 4. bonus

Answer: 7. 7 and 3 are integer literals. score and bonus are names. total receives the calculated value 10.

Hints: Look for a value written directly. / A name refers to a value but is not itself the literal.

**Formative check:** What value does total receive?

Options: 1. 73 | 2. 7 | 3. 3 | 4. 10

Answer: 10. Read the values of score and bonus, then add them.

Hints: Recall the rule from the explanation without looking at the answer. / Read the values of score and bonus, then add them.

**Transfer:** Explain how naming a tax rate avoids repeating a magic number.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### Name versus value

ID: `kinetic.beginner.state.02.v1` · Version 1.0.0 · 5 min · Skill `coding.variables`

Source SHA-256: `ed4ec04c243f14005b152fe10c55c3e06cc598575024bd25929e0f895abe9509`

A variable name is an identifier used to refer to a value or object. Names can differ even when values are equal; a name and its value are not interchangeable. The storage and binding semantics vary by language.

**Worked example:** In pseudocode, apples ← 5; oranges ← 5. Later apples ← 6.

Initially the names have equal integer values. Updating apples does not by itself update oranges.

**Guided question:** What is oranges after the final assignment?

Options: 1. 6 | 2. 5 | 3. 11 | 4. Unknown

Answer: 5. Initially the names have equal integer values. Updating apples does not by itself update oranges.

Hints: Track each named state separately. / Only apples is assigned in the final statement.

**Formative check:** Which is the identifier in score ← 10?

Options: 1. 10 | 2. ← | 3. score | 4. Both score and 10

Answer: score. The identifier names the assignment target.

Hints: Reconstruct the relevant rule from memory. / Check the operation and its boundary or representation.

**Transfer:** Draw a state table for two separate counters that start with the same value.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### Assignment direction

ID: `kinetic.beginner.state.03.v1` · Version 1.0.0 · 9 min · Skill `coding.variables`

Source SHA-256: `96cbf69843554a139c6adf9e352c0d15ae0a3c1e0eb2c9aaa73f334f3137ce59`

In this pseudocode notation, target ← expression means evaluate the expression and write its value to the named target. Unlike a mathematical equation, it is directional. We read existing values before changing the target.

**Worked example:** a ← 2; b ← 9; a ← b

a becomes 9 and b remains 9. The assignment does not move or erase the source value.

**Guided question:** What does a ← b update?

Options: 1. Only b | 2. Both names | 3. Only a | 4. Neither

Answer: Only a. a becomes 9 and b remains 9. The assignment does not move or erase the source value.

Hints: Find the name on the left of the arrow. / Read the source value without changing its binding.

**Formative check:** If a=4 and b=8, what happens after b ← a?

Options: 1. a=8,b=8 | 2. a=4,b=4 | 3. a=8,b=4 | 4. a=4,b=8

Answer: a=4,b=4. Read a and assign that value to b.

Hints: Reconstruct the relevant rule from memory. / Check the operation and its boundary or representation.

**Transfer:** Explain why reversing the assignment direction changes the result.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### Reassignment

ID: `kinetic.beginner.state.04.v1` · Version 1.0.0 · 9 min · Skill `coding.variables`

Source SHA-256: `226d896cf4500f2cd2b96ce37d8d4eadd84ee7e8186c3d6511088e4e1fe2258a`

Assignment evaluates its right-hand expression using the current state, then changes the target binding or storage location. A later assignment can replace an earlier value. It is an operation in time, not an algebraic equation that must remain true forever.

**Worked example:** x = 4; x = x + 2; x = x * 3

The states are 4, then 6, then 18. Each right-hand expression uses the value from the preceding state.

**Guided question:** What is x immediately after x = x + 2?

Options: 1. 4 | 2. 2 | 3. 6 | 4. 12

Answer: 6. The states are 4, then 6, then 18. Each right-hand expression uses the value from the preceding state.

Hints: Evaluate the right side before writing. / Use the current value 4.

**Formative check:** What is x after all three assignments?

Options: 1. 18 | 2. 6 | 3. 12 | 4. 24

Answer: 18. The final expression uses 6, not the original 4.

Hints: Recall the rule from the explanation without looking at the answer. / The final expression uses 6, not the original 4.

**Transfer:** Dry-run a balance that receives a deposit and then a withdrawal.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### Trace a sequence of assignments

ID: `kinetic.beginner.state.05.v1` · Version 1.0.0 · 9 min · Skill `coding.variables`

Source SHA-256: `69bdf92733821e7c1c7066da929c870298bcdeb95042a40eb12ef0475fe146a8`

A dry run records state after each executed instruction. Later expressions read the most recent state. Write one row per assignment to avoid mistakenly using the original values.

**Worked example:** x ← 2; y ← x+3; x ← y-1; y ← x+y

The states are (2, unassigned), (2,5), (4,5), (4,9).

**Guided question:** What is x after the third assignment?

Options: 1. 2 | 2. 5 | 3. 4 | 4. 9

Answer: 4. The states are (2, unassigned), (2,5), (4,5), (4,9).

Hints: First compute y from x=2. / Then subtract one from the current y.

**Formative check:** What is the final y?

Options: 1. 7 | 2. 5 | 3. 4 | 4. 9

Answer: 9. The final expression adds current x=4 and y=5.

Hints: Reconstruct the relevant rule from memory. / Check the operation and its boundary or representation.

**Transfer:** Construct a trace table for a running total and a separate count.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### Swap with a temporary

ID: `kinetic.beginner.state.06.v1` · Version 1.0.0 · 9 min · Skill `coding.variables`

Source SHA-256: `cc640a6489564512fbfa2239b17b23a2836f237ba9be19e285d3aae0b63a41d0`

To exchange two values using ordinary sequential assignment, save one value before overwriting it. The temporary variable preserves information that would otherwise be lost. Some languages support parallel assignment; the temporary technique illustrates the universal state transition.

**Worked example:** a=3; b=8; temp=a; a=b; b=temp

temp retains 3, a becomes 8, and b becomes 3. The original pair is preserved with its positions exchanged.

**Guided question:** After temp=a and a=b, what is temp?

Options: 1. 8 | 2. 3 | 3. 11 | 4. 0

Answer: 3. temp retains 3, a becomes 8, and b becomes 3. The original pair is preserved with its positions exchanged.

Hints: Track the saved value before a changes. / A copied integer value does not change when a is reassigned.

**Formative check:** Why does a=b; b=a fail to swap distinct integers?

Options: 1. It reverses twice | 2. It changes their types | 3. It loses the original a before b is assigned | 4. It always causes overflow

Answer: It loses the original a before b is assigned. Both assignments end up using the original b.

Hints: Recall the rule from the explanation without looking at the answer. / Both assignments end up using the original b.

**Transfer:** Use the same swap operation to explain one adjacent swap in bubble sort.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

## Question candidates

Bank: `app/data/releases/foundation_review_candidates.json`. Every item is bound to `coding.variables`, version `1.0.0`, 2 estimated minutes. A reserved check must not appear in guided practice.

### bc-launch-vars-practice-reassign

Guided practice · Family `guided-reassign`

Source SHA-256: `f10b21eba90dd54cdb1d820fc7302a1dfbcfd8b35fa9de76f279c1c16362f29f`

What does this Python 3 program print?

```python
x = 5
x = x + 4
print(x)
```

Options: 1. `5` | 2. `9` | 3. `4` | 4. `54`

Answer: `9`. 5 + 4 is 9; the assignment updates x.

Hints: Evaluate the right side using the old x. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-practice-copy

Guided practice · Family `guided-copy`

Source SHA-256: `6ae85edeb83f6550722c8ea7afa7a043c34038b4d752730e2b472730ba9ef85f`

What does this Python 3 program print?

```python
a = 6
b = a
a = 12
print(b)
```

Options: 1. `12` | 2. `18` | 3. `6` | 4. `0`

Answer: `6`. Reassigning a does not reassign b; b still refers to the integer 6.

Hints: Track b separately after the assignment. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-literal

Reserved independent check · Family `literal-expression`

Source SHA-256: `0db7cb58413dbf1579d288e344f146b5451d944f97f917d783863aaa3d3fccb4`

What does this Python 3 program print?

```python
n = 11
print(3 + n)
```

Options: 1. `11` | 2. `14` | 3. `311` | 4. `8`

Answer: `14`. n refers to 11, so 3 + 11 is 14.

Hints: Separate the literal 3 from the value of n. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-target

Reserved independent check · Family `assignment-direction`

Source SHA-256: `7b2fa2fadd77f75b809c58f42177b96c968eb540eda35f14ce634d1f4772eeb0`

What does this Python 3 program print?

```python
left = 2
right = 8
right = left
print(left, right)
```

Options: 1. `8 8` | 2. `2 8` | 3. `2 2` | 4. `8 2`

Answer: `2 2`. Only right is assigned; both names now refer to 2.

Hints: Which name is on the left of the assignment operator? / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-update

Reserved independent check · Family `sequential-update`

Source SHA-256: `5208cf9ef7f3efc68d0ad1b07c9b069d0e58e10999fadf20547eff4b1afe3a06`

What does this Python 3 program print?

```python
stock = 10
stock = stock - 3
stock = stock + 2
print(stock)
```

Options: 1. `5` | 2. `12` | 3. `7` | 4. `9`

Answer: `9`. The stock changes from 10 to 7 to 9.

Hints: Write the value after each update. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-dependent

Reserved independent check · Family `dependency-trace`

Source SHA-256: `73f7be01128d88e6af0fdfecc1c357d4e581e6eb5827ece9446a57a9288393d3`

What does this Python 3 program print?

```python
x = 3
y = x + 4
x = y * 2
print(x, y)
```

Options: 1. `6 7` | 2. `14 7` | 3. `14 14` | 4. `3 7`

Answer: `14 7`. y becomes 7 and x becomes 14; y does not change.

Hints: Compute y before the final assignment. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-swap

Reserved independent check · Family `temporary-swap`

Source SHA-256: `8495c1b536d1cd00d7bf98b8a91565c54d763a76845521c47a3f853b62c5e86c`

What does this Python 3 program print?

```python
red = 4
blue = 9
saved = blue
blue = red
red = saved
print(red, blue)
```

Options: 1. `4 9` | 2. `9 9` | 3. `9 4` | 4. `4 4`

Answer: `9 4`. The temporary holds 9; blue receives 4 and red receives 9.

Hints: Keep the saved value separate from red and blue. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-independent

Reserved independent check · Family `independent-bindings`

Source SHA-256: `27babe0aed665be1a4c94b26daaeb4583072d67b1e17be1b528a50fafe1dc893`

What does this Python 3 program print?

```python
a = 7
b = 7
c = a
b = b + 1
print(a, b, c)
```

Options: 1. `8 8 8` | 2. `7 8 7` | 3. `7 7 8` | 4. `8 7 7`

Answer: `7 8 7`. The update changes b to 8, while a and c stay 7.

Hints: Only one name is updated by the fourth statement. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-lost-value

Reserved independent check · Family `overwritten-original`

Source SHA-256: `e9b311917af5c0cd589e310f44de14b917eb85ae2b86c2ed003a2c0931c31ab9`

What does this Python 3 program print?

```python
p = 1
q = 5
p = q
q = p
print(p, q)
```

Options: 1. `5 1` | 2. `1 5` | 3. `1 1` | 4. `5 5`

Answer: `5 5`. The original p is lost; both assignments use 5.

Hints: After p = q, does either name still refer to 1? / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-accumulator

Reserved independent check · Family `running-total`

Source SHA-256: `cf7a4f03140b506d31eacf07f9bf13a80aa23aa282f471d3bd1c3f1b72d7d7d4`

What does this Python 3 program print?

```python
total = 0
count = 2
total = total + count
count = 5
total = total + count
print(total)
```

Options: 1. `5` | 2. `2` | 3. `7` | 4. `0`

Answer: `7`. The first addition gives 2, then adding 5 gives 7.

Hints: Track total after each addition. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-retest

Reserved independent check · Family `swap-application`

Source SHA-256: `015f34d38dbf7e66d15b555f8dca3f547c1cec6b20f3150fa5a88a54bc4330cb`

What does this Python 3 program print?

```python
a = 12
b = 3
old = a
a = b
b = old
print(a - b)
```

Options: 1. `9` | 2. `0` | 3. `-9` | 4. `15`

Answer: `-9`. a becomes 3 and b becomes 12; 3 - 12 is -9.

Hints: Save the original a before tracing the two assignments. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

### bc-launch-vars-check-delayed

Reserved independent check · Family `updated-source`

Source SHA-256: `cc9dcc78f2b9bf770b243a275336fa41b91e893e4f933c366120b413ad300b77`

What does this Python 3 program print?

```python
x = 2
y = 9
x = x + y
y = x - y
print(x, y)
```

Options: 1. `11 2` | 2. `11 9` | 3. `2 9` | 4. `2 2`

Answer: `11 2`. x becomes 11; the next expression uses 11 - 9, giving 2.

Hints: Use the updated x when computing y. / Trace each assignment in order in a state table.

Reviewer decision: PENDING · Reviewer: — · Evidence: —

## Release procedure

1. A named human reviewer records an actual decision for each exact source hash, including verification evidence. Reject or fix inaccurate items; a changed payload requires a fresh hash and review.
2. For approved lessons only, add the reviewed fields from `python -m scripts.foundation_review_packet` to `backend/app/data/releases/lesson_approvals.json`. The decision must be `APPROVED`; reviewer, review_evidence and reviewed_at must be genuine. Do not edit the immutable draft labels.
3. For approved questions, use the existing `scripts.question_release` operator workflow: register, automated_checked, human_reviewed, trust, publish. Each transition requires the exact source hash, named actor and evidence reason; registration uses the exact candidate_binding. Do not create fake review records.
4. Run `tests/test_foundation_release_packet.py` and `tests/test_foundation_planner_postgres.py` in isolated PostgreSQL CI, plus full frontend/backend gates. The latter simulates approved fixture metadata only and checks the Today → teaching → guided practice → independent checks → weekly path. Do not run against production.
5. Before deploy, verify the target branch contains the reviewed source hashes. After deployment, use an authorized test account for the actual student journey, check release counts and latency, and keep the prior deployment available for rollback.
