"""Additional bounded concept models; no eval or execution of learner code.
Each model has an explicit question, calculation, misconception prediction and known-answer fixture.
"""
from math import gcd,lcm,perm,comb,isqrt,ceil
from functools import reduce
from collections import Counter
SPECS={}; RULES={}; CASES={}; NOTES={}
def add(key,title,domain,fields,question,rule,formula,hint,wrong,case,expected,unit='integer'):
    SPECS[key]=(title,formula,domain,fields)
    RULES[key]=(question,rule,formula,hint,wrong,unit)
    CASES[key]=(case,expected)
    NOTES[key]={'principle':formula,'strategy':hint}
def F(*names,lo=1,hi=12):return [(n,lo,hi) for n in names]
# Aptitude: each quantity is explicit about units and rounding.
add('apt_hcf','Highest common factor','aptitude.number_system',F('A','B'), 'Find the HCF of {0} and {1}.',gcd,'A common divisor must divide both numbers.','Use Euclidean remainders until zero.',lambda a,b:min(a,b),[8,12],4)
add('apt_lcm','Least common multiple','aptitude.number_system',F('A','B'),'Find the LCM of {0} and {1}.',lcm,'LCM = product / HCF.','Find the common factor before multiplying.',lambda a,b:a*b,[8,12],24)
add('apt_remainder','Remainders','aptitude.number_system',F('Dividend',hi=100)+F('Divisor'),'What is the remainder of {0} divided by {1}?',lambda a,b:a%b,'Dividend = divisor × quotient + remainder.','Find the largest multiple not exceeding the dividend.',lambda a,b:a//b,[17,5],2)
add('apt_divisibility','Divisibility by 9','aptitude.number_system',F('Hundreds','Tens','Ones',lo=0,hi=9),'For the number with digits {0}, {1}, {2}, what is its remainder modulo 9?',lambda a,b,c:(a+b+c)%9,'Powers of ten are congruent to one modulo 9.','Sum the digits, then take the remainder.',lambda a,b,c:(a+b+c),[3,4,5],3)
add('apt_fraction','Fraction of a quantity','aptitude.fractions',F('Denominator','Numerator','Units per denominator'),'Find {1}/{0} of {0} × {2}.',lambda d,n,k:n*k,'Divide the whole into denominator-sized equal parts, then multiply.','Cancel the denominator first.',lambda d,n,k:d*k,[5,3,4],12)
add('apt_discount','Discount','aptitude.profit_loss',F('Price in hundreds of rupees')+F('Discount percent',hi=80),'A price of ₹{0}00 is discounted by {1}%. Find the new price in rupees.',lambda p,d:p*(100-d),'Selling price = original price × (100 − discount)/100.','The discount is not the final price.',lambda p,d:p*d,[5,20],400)
add('apt_reverse_percent','Reverse percentage','aptitude.percentage',F('Original units of ₹100')+F('Increase percent',hi=80),'An amount becomes {0} × (100 + {1}) rupees after a {1}% rise. Find the original rupees.',lambda a,r:100*a,'Divide the final amount by the growth factor.','Undo multiplication, not subtraction of the same percentage.',lambda a,r:a*(100+r)*(100-r)//100,[5,20],500)
add('apt_age','Age difference','aptitude.ages',F('Younger age','Age gap','Years later'),'A is {0} years old, B is {1} years older. What is B’s age after {2} years?',lambda a,d,t:a+d+t,'Both ages increase by the same elapsed time.','First recover B’s current age.',lambda a,d,t:a+t,[8,4,3],15)
add('apt_train','Train crossing a platform','aptitude.speed_distance',F('Train length m','Platform length m')+F('Speed m/s'),'A {0} m train crosses a {1} m platform at {2} m/s. How many whole metres must it travel to clear the platform?',lambda a,b,v:a+b,'The rear must clear the far end: distance = train length + platform length.','Draw the front and rear positions.',lambda a,b,v:b,[8,12,3],20)
add('apt_boat','Upstream speed','aptitude.speed_distance',F('Still-water speed increment','Current speed'),'Still-water speed is {0}+{1} km/h; current is {1} km/h. Upstream speed?',lambda a,b:a,'Upstream subtracts current from still-water speed.','Subtract rather than add the current.',lambda a,b:a+2*b,[8,3],8)
add('apt_pipes','Inlet and outlet','aptitude.time_work',F('Net litres/min','Outlet litres/min','Minutes'),'An inlet supplies {0}+{1} L/min; outlet drains {1} L/min. Net litres after {2} minutes?',lambda a,b,t:a*t,'Net rate = inlet − outlet. Multiply by elapsed time.','Track inflow and outflow separately.',lambda a,b,t:(a+2*b)*t,[4,2,5],20)
add('apt_partnership','Capital-time share','aptitude.ratio',F('A capital units','A months','B capital units','B months'),'A invests {0} units for {1} months, B {2} for {3}. What is A’s capital-time weight?',lambda a,t,b,u:a*t,'Profit weights are capital multiplied by time.','Do not compare capital alone.',lambda a,t,b,u:a,[4,5,6,2],20)
add('apt_permutation','Ordered arrangements','aptitude.combinatorics',F('Objects',lo=3,hi=10)+F('Slots',lo=1,hi=3),'How many ordered selections of {1} distinct objects from {0}?',perm,'Each occupied slot reduces the remaining choices by one.','Multiply n, n−1, ... for the number of slots.',comb,[5,3],60)
add('apt_dice','Two dice outcomes','aptitude.probability',F('Target sum',lo=2,hi=12),'How many ordered outcomes of two fair six-sided dice sum to {0}?',lambda t:sum(a+b==t for a in range(1,7) for b in range(1,7)),'Enumerate ordered pairs, not just unordered pairs.','For each first die, check the required second die.',lambda t:(sum(a+b==t for a in range(1,7) for b in range(1,7))+1)//2,[7],6)
add('apt_rectangle','Rectangle area','aptitude.geometry',F('Length','Width'),'Area of a {0} by {1} rectangle?',lambda a,b:a*b,'Area counts unit squares in rows and columns.','Multiply dimensions, not perimeter.',lambda a,b:2*(a+b),[6,4],24,'square units')
add('apt_cuboid','Cuboid volume','aptitude.mensuration',F('Width','Height','Depth'),'Volume of a cuboid with dimensions {0}, {1}, {2}?',lambda a,b,c:a*b*c,'Volume counts layers of unit cubes: width × height × depth.','Find one layer’s area, then multiply by depth.',lambda a,b,c:2*(a*b+b*c+a*c),[3,4,5],60,'cubic units')
add('apt_surface','Cuboid surface area','aptitude.mensuration',F('Width','Height','Depth'),'Total surface area of a cuboid with dimensions {0}, {1}, {2}?',lambda a,b,c:2*(a*b+b*c+a*c),'Three pairs of opposite rectangular faces form the surface.','Add the three distinct face areas and double.',lambda a,b,c:a*b*c,[3,4,5],94,'square units')
add('apt_triangle','Triangle area','aptitude.geometry',F('Half base','Height'),'Triangle base is 2 × {0}, height {1}. Area?',lambda a,b:a*b,'A triangle occupies half of a rectangle with the same base and height.','Multiply base and height, then halve.',lambda a,b:2*a*b,[4,5],20,'square units')
add('apt_linear','Linear equation','aptitude.algebra',F('Coefficient','Offset','Solution scale'),'Solve {0}x + {1} = {0} × {2} + {1}.',lambda a,b,x:x,'Apply inverse operations to both sides.','Subtract the offset before dividing.',lambda a,b,x:a*x,[3,4,7],7)
add('apt_ap_sum','Arithmetic progression sum','aptitude.series',F('First term','Difference','Terms'),'Sum {2} terms of an AP starting at {0} with difference {1}.',lambda a,d,n:n*(2*a+(n-1)*d)//2,'Pair the first and last terms to obtain a constant pair sum.','Use n × (first + last) / 2.',lambda a,d,n:a+(n-1)*d,[2,3,4],26)
# Reasoning and computational thinking
add('reason_geometric','Geometric series','reasoning.series',F('First term',hi=5)+F('Multiplier',lo=2,hi=4)+F('Term number',hi=6),'Term {2} of a sequence starting {0}, multiplying by {1} each step?',lambda a,r,n:a*r**(n-1),'A geometric sequence has a constant multiplicative ratio.','The first term has exponent zero.',lambda a,r,n:a*r*n,[2,3,4],54)
add('reason_clock','Clock hand positions','reasoning.clocks',F('Hour',lo=0,hi=11),'At exactly {0}:00, smaller angle between clock hands?',lambda h:min(h*30,360-h*30),'Each hour mark is 30 degrees; use the smaller circular arc.','Compare clockwise and counterclockwise distances.',lambda h:h*30,[8],120,'degrees')
add('reason_calendar','Weekday arithmetic','reasoning.calendar',F('Starting weekday (Mon=0)',lo=0,hi=6)+F('Days later',hi=100),'Starting weekday index {0}, after {1} days what weekday index (Mon=0)?',lambda d,n:(d+n)%7,'Weekdays repeat in cycles of seven.','Add elapsed days, then reduce modulo seven.',lambda d,n:n%7,[4,10],0)
add('reason_code_shift','Alphabet shift','reasoning.coding',F('Letter index A=0',lo=0,hi=25)+F('Shift',hi=25),'Shift letter index {0} forward {1}, wrapping A=0 through Z=25. New index?',lambda a,b:(a+b)%26,'Alphabet positions wrap after 26 symbols.','Reduce the sum modulo 26.',lambda a,b:a+b,[24,4],2)
add('reason_seating','Linear seating gaps','reasoning.seating',F('Left position','Gap size'),'A sits at position {0}, B is {1}+1 positions to the right. How many people between them?',lambda a,b:b,'Exclude both endpoint seats.','Difference of positions minus one.',lambda a,b:b+1,[3,4],4)
add('reason_set_union','Set overlap','reasoning.sets',F('Only A','Only B','Both'),'Only A: {0}, only B: {1}, both: {2}. How many belong to at least one?',lambda a,b,c:a+b+c,'Union counts overlapping members once.','Add the three disjoint regions.',lambda a,b,c:a+b+2*c,[4,5,3],12)
add('reason_manhattan','Grid distance','reasoning.directions',F('Horizontal displacement','Vertical displacement',lo=-12,hi=12),'Grid movement without diagonals: displacement ({0},{1}). Minimum steps?',lambda x,y:abs(x)+abs(y),'Each axis must be traversed independently.','Take absolute values before adding.',lambda x,y:x+y,[-3,4],7)
add('ct_demorgan','De Morgan law','ct.boolean',F('A','B',lo=0,hi=1),'NOT(A AND B), with A={0}, B={1}. 0=false, 1=true.',lambda a,b:1-(a&b),'Negating AND is equivalent to OR of the negations.','Negate the combined truth value.',lambda a,b:(1-a)&(1-b),[0,1],1)
add('ct_short_circuit','Short-circuit evaluation','ct.boolean',F('Left truth value','Right truth value',lo=0,hi=1),'For left={0} AND right={1}, how many operands are evaluated with left-to-right short-circuiting?',lambda a,b:1+a,'AND skips its right operand when left is false.','Determine whether the left operand already decides the result.',lambda a,b:2,[0,1],1)
add('pseudo_bounds','Exclusive loop bound','pseudocode.loops',F('Start','Width'),'Loop i from {0} inclusive to {0}+{1} exclusive. Iterations?',lambda a,w:w,'An exclusive upper bound is not visited.','Subtract start from stop.',lambda a,w:w+1,[3,5],5)
add('pseudo_break','Break exits loop','pseudocode.loops',F('Stop index','Extra available iterations'),'Loop i=0..{0}+{1}; break before processing i={0}. Processed iterations?',lambda a,b:a,'Break exits before the remaining loop body.','Count indices 0 through stop−1.',lambda a,b:a+1,[4,3],4)
add('pseudo_continue','Continue skips iteration','pseudocode.loops',F('Upper bound'),'Loop i=1..{0}; continue on even i. How many times is the remaining body executed?',lambda n:(n+1)//2,'Continue skips only the current iteration.','Count odd indices.',lambda n:n//2,[7],4)
add('pseudo_return','Function return','pseudocode.functions',F('Argument','Multiplier','Offset'),'f(x) returns x × {1} + {2}. What is f({0})?',lambda x,m,b:x*m+b,'A return value flows back to the caller.','Substitute the argument into the function body.',lambda x,m,b:x+m+b,[3,4,5],17)
# DSA: distinct bounded algorithms / invariants
add('dsa_inversions','Inversion counting','dsa.sorting',F('a','b','c','d',lo=-5,hi=9),'How many index pairs i<j have a[i]>a[j] in [{0},{1},{2},{3}]?',lambda *a:sum(x>y for i,x in enumerate(a) for y in a[i+1:]),'An inversion is an out-of-order pair, not just an adjacent pair.','Compare each element with all later elements.',lambda *a:sum(x>y for x,y in zip(a,a[1:])),[4,3,2,1],6)
add('dsa_distinct','Distinct count','dsa.hashing',F('a','b','c','d',lo=0,hi=5),'Distinct values in [{0},{1},{2},{3}]?',lambda *a:len(set(a)),'A set stores each distinct value once.','Ignore repeated occurrences.',lambda *a:len(a),[1,2,1,3],3)
add('dsa_frequency','Frequency maximum','dsa.hashing',F('a','b','c','d',lo=0,hi=3),'Largest occurrence count of any value in [{0},{1},{2},{3}]?',lambda *a:max(Counter(a).values()),'Frequency is a count, not the value being counted.','Build a frequency map.',lambda *a:max(a),[2,2,2,3],3)
add('dsa_xor','XOR cancellation','dsa.bits',F('Repeated value','Unpaired value',lo=0,hi=31),'Compute {0} XOR {1} XOR {0}.',lambda a,b:a^b^a,'Equal values cancel under XOR; zero is the identity.','Reorder using associativity and commutativity.',lambda a,b:a|b,[7,3],3)
add('dsa_bitmask','Bitmask membership','dsa.bits',F('Mask',lo=0,hi=63)+F('Bit index',lo=0,hi=5),'Is bit {1} of mask {0} set? 1 yes, 0 no.',lambda m,i:(m>>i)&1,'Shift the requested bit into the least significant position.','Mask with one after shifting.',lambda m,i:m&1,[10,3],1)
add('dsa_fibonacci','Fibonacci DP','dsa.dp',F('Index',lo=0,hi=12),'F({0}) with F(0)=0, F(1)=1?',lambda n:reduce(lambda ab,_:(ab[1],sum(ab)),range(n),(0,1))[0],'Each state depends on the previous two states.','Start at F(0), F(1) and update the pair.',lambda n:n,[8],21)
add('dsa_grid_paths','Grid path DP','dsa.dp',F('Right moves','Down moves',hi=8),'Paths using exactly {0} right moves and {1} down moves, no obstacles?',lambda a,b:comb(a+b,a),'Each path is an ordering of right and down moves.','Choose positions for one type of move.',lambda a,b:a*b,[3,2],10)
add('dsa_stairs','Climbing stairs','dsa.dp',F('Stairs',lo=1,hi=12),'Ways to climb {0} stairs using steps of size 1 or 2?',lambda n:reduce(lambda ab,_:(ab[1],sum(ab)),range(n),(1,1))[0],'The last move is either one stair or two stairs.','Use ways(0)=1 and ways(1)=1.',lambda n:n,[5],8)
add('dsa_knapsack','0/1 knapsack','dsa.dp',F('Weight A','Value A','Weight B','Value B','Capacity',hi=10),'Items (weight,value)=({0},{1}),({2},{3}); capacity {4}. Maximum value, each item at most once?',lambda a,x,b,y,c:max(0,x if a<=c else 0,y if b<=c else 0,x+y if a+b<=c else 0),'Compare feasible subsets; each item is selected at most once.','Test empty, A, B and both.',lambda a,x,b,y,c:x+y,[3,7,4,9,5],9)
add('dsa_tree_nodes','Perfect binary tree','dsa.trees',F('Levels',lo=1,hi=8),'Number of nodes in a perfect binary tree with {0} levels, root at level 1?',lambda h:2**h-1,'Each level doubles the previous level’s node count.','Sum 1+2+4+... through the last level.',lambda h:2**(h-1),[4],15)
add('dsa_tree_edges','Tree edge invariant','dsa.trees',F('Nodes',hi=100),'Edges in a connected acyclic undirected graph with {0} vertices?',lambda n:n-1,'A tree adds exactly one connecting edge per new vertex.','Start with a single vertex and no edges.',lambda n:n,[8],7)
add('dsa_complete_edges','Complete graph','dsa.graphs',F('Vertices',hi=30),'Edges in a simple undirected complete graph of {0} vertices?',lambda n:n*(n-1)//2,'Every unordered pair of distinct vertices has one edge.','Avoid counting both directions.',lambda n:n*(n-1),[5],10)
add('dsa_heap_parent','Heap indexing','dsa.heap',F('Child index',lo=1,hi=31),'Parent index of node {0} in a zero-based binary heap?',lambda i:(i-1)//2,'Children of index p are 2p+1 and 2p+2.','Invert the child-index relation.',lambda i:i//2,[8],3)
add('dsa_hash_bucket','Modulo hashing','dsa.hashing',F('Key',lo=0,hi=100)+F('Buckets'),'Bucket for key {0} in a table of {1} buckets using key modulo bucket count?',lambda k,n:k%n,'Modulo maps keys to indices from zero to capacity minus one.','Use the remainder, not the quotient.',lambda k,n:k//n,[27,8],3)
add('dsa_binary_steps','Binary search worst case','dsa.binary_search',F('Sorted array length',hi=100),'Maximum midpoint comparisons for ordinary binary search on {0} elements?',lambda n:n.bit_length(),'Each comparison removes the midpoint and at least one half of the remainder.','Count halvings until the interval is empty.',lambda n:n,[16],5)
# Language-specific semantics, bounded examples (not a general compiler)
add('c_modulo','C remainder sign','c.operators',F('Negative dividend magnitude','Positive divisor'),'In C99+, evaluate (-{0}) % {1}.',lambda a,b:-(a%b),'C integer division truncates toward zero; remainder has dividend sign or zero.','Compute positive remainder then restore dividend sign.',lambda a,b:(-a)%b,[7,3],-1)
add('c_pointer_offset','C pointer indexing','c.pointers',F('Element size bytes','Index',hi=10),'For an in-bounds pointer to an array, byte offset of p+{1} when sizeof(*p)={0}?',lambda s,i:s*i,'Pointer arithmetic scales by pointed-to element size.','Multiply element index by element size.',lambda s,i:i,[4,3],12,'bytes')
add('c_string_size','C string terminator','c.strings',F('Visible ASCII characters'),'Minimum char array capacity for a C string of {0} ASCII characters?',lambda n:n+1,'A C string ends with a null character.','Reserve one extra char for the terminator.',lambda n:n,[5],6)
add('c_unsigned','C unsigned conversion','c.types',F('Negative magnitude',hi=100),'Convert -{0} to uint8_t on an implementation providing it. Result?',lambda n:(-n)%256,'Unsigned conversion reduces modulo 2^width.','For 8 bits, use modulo 256.',lambda n:n,[3],253)
add('cpp_vector_size','C++ vector size','cpp.collections',F('Initial size','Pushes','Pops from initial size',hi=5),'Vector initially has {0}+{2} elements; push {1}, then pop {2}. Final size?',lambda a,b,c:a+b,'push_back adds one, pop_back removes one.','Track size, not capacity.',lambda a,b,c:a+b+c,[3,4,2],7)
add('cpp_pass_value','C++ pass by value','cpp.functions',F('Original','Increment'),'int x={0}; void f(int y) increments y by {1}; f(x); value of x?',lambda x,k:x,'A by-value parameter is a separate object.','Distinguish caller storage from parameter storage.',lambda x,k:x+k,[5,3],5)
add('cpp_virtual','C++ virtual dispatch','cpp.oop',F('Base return','Derived return'),'Base::f returns {0}, Derived::f overrides virtual f returning {1}. Call through Base& bound to Derived. Result?',lambda a,b:b,'Virtual calls use the dynamic type of the object.','Check the actual object type.',lambda a,b:a,[2,7],7)
add('python_floor','Python floor division','python.operators',F('Negative magnitude','Divisor'),'Evaluate -{0} // {1} in Python.',lambda a,b:(-a)//b,'Floor division rounds toward negative infinity.','Locate the greatest integer not exceeding the quotient.',lambda a,b:-(a//b),[7,3],-3)
add('python_range','Python range length','python.loops',F('Stop','Positive step'),'len(range(0,{0},{1}))?',lambda n,s:len(range(0,n,s)),'range excludes stop and advances by step.','List indices starting at zero below stop.',lambda n,s:n//s,[7,3],3)
add('python_dict','Python dictionary overwrite','python.collections',F('Initial value','New value'),'A dictionary has key "k" with value {0}; assign d["k"]={1}. Final value at "k"?',lambda a,b:b,'Assignment to an existing dictionary key replaces its value.','The key identifies one mapping.',lambda a,b:a+b,[2,5],5)
add('python_negative_index','Python negative indexing','python.collections',F('Length',lo=3,hi=12)+F('Offset from end',lo=1,hi=3),'For list(range({0})), value at index -{1}?',lambda n,k:n-k,'Negative indices count backward from the end.','Translate negative index by adding length.',lambda n,k:k,[8,2],6)
add('java_division','Java integer division','java.operators',F('Negative magnitude','Divisor'),'Java int expression (-{0}) / {1}. Result?',lambda a,b:-(a//b),'Integer division truncates toward zero.','Discard fractional part of the quotient.',lambda a,b:(-a)//b,[7,3],-2)
add('java_remainder','Java remainder','java.operators',F('Negative magnitude','Divisor'),'Java int expression (-{0}) % {1}. Result?',lambda a,b:-(a%b),'Remainder follows the dividend sign.','Use dividend = quotient × divisor + remainder.',lambda a,b:(-a)%b,[7,3],-1)
add('java_array_length','Java array length','java.arrays',F('Length'),'Last valid index of new int[{0}]?',lambda n:n-1,'Java arrays are zero-indexed and bounds checked.','Subtract one from length.',lambda n:n,[8],7)
add('java_static','Java static field','java.oop',F('Initial shared count','Objects created'),'A static count starts at {0}; each of {1} new objects increments it once. Final shared count?',lambda a,b:a+b,'A static field belongs to the class, not each instance.','Accumulate increments in one shared field.',lambda a,b:a+1,[3,4],7)
# Core CS
add('sql_distinct','SQL DISTINCT','sql.select',F('a','b','c','d',lo=0,hi=4),'SELECT DISTINCT v FROM t, where v values are {0},{1},{2},{3}. Number of rows?',lambda *a:len(set(a)),'DISTINCT eliminates duplicate result rows.','Count unique projected values.',lambda *a:len(a),[1,2,1,3],3)
add('sql_cross','SQL CROSS JOIN','sql.joins',F('Left rows','Right rows'),'Rows from CROSS JOIN of tables with {0} and {1} rows?',lambda a,b:a*b,'Each left row pairs with every right row.','Multiply the two cardinalities.',lambda a,b:a+b,[3,4],12)
add('sql_union_all','SQL UNION ALL','sql.set_operations',F('First rows','Second rows'),'UNION ALL of result sets with {0} and {1} rows. Total rows?',lambda a,b:a+b,'UNION ALL preserves duplicates.','Add result cardinalities.',lambda a,b:max(a,b),[3,4],7)
add('sql_offset','SQL OFFSET and LIMIT','sql.select',F('Rows','Offset','Limit'),'Ordered result has {0} rows. OFFSET {1} LIMIT {2}. Number returned?',lambda n,o,l:min(l,max(0,n-o)),'Skip offset rows, then return at most limit rows.','Clamp the remaining row count at zero.',lambda n,o,l:l,[8,6,5],2)
add('db_cartesian','Relational product','dbms.relational_algebra',F('A tuples','B tuples'),'Cardinality of Cartesian product of relations of sizes {0} and {1}?',lambda a,b:a*b,'Cartesian product forms all ordered tuple pairs.','Each A tuple pairs with every B tuple.',lambda a,b:a+b,[2,5],10)
add('os_page_offset','Page offset','os.memory',F('Address',lo=0,hi=100)+F('Page size bytes',lo=4,hi=16),'Byte offset for virtual address {0} and page size {1} bytes?',lambda a,b:a%b,'Address = page number × page size + offset.','Take the remainder of address / page size.',lambda a,b:a//b,[35,8],3)
add('os_page_number','Virtual page number','os.memory',F('Address',lo=0,hi=100)+F('Page size bytes',lo=4,hi=16),'Virtual page number for address {0}, page size {1}?',lambda a,b:a//b,'Integer quotient identifies the virtual page.','Divide address by page size, discard remainder.',lambda a,b:a%b,[35,8],4)
add('os_turnaround','Turnaround time','os.scheduling',F('Arrival time','Elapsed time'),'Process arrives at {0}, finishes at {0}+{1}. Turnaround time?',lambda a,t:t,'Turnaround = completion time − arrival time.','Subtract arrival from completion.',lambda a,t:a+t,[3,7],7)
add('os_semaphore','Semaphore permits','os.sync',F('Initial permits','Released permits','Acquired permits',hi=5),'Semaphore starts with {0}+{2} permits, releases {1}, acquires {2}. Remaining permits?',lambda a,b,c:a+b,'Release increments permits; successful acquire decrements.','Track each operation in order.',lambda a,b,c:a+b+2*c,[2,3,4],5)
add('cn_bandwidth','Bandwidth conversion','cn.networking',F('Megabits per second',hi=100),'At {0} Mbit/s, how many kilobits per second (decimal SI)?',lambda a:a*1000,'Mega is 1000 kilo in decimal networking units.','Multiply by 1000, not 1024.',lambda a:a*1024,[8],8000,'kbit/s')
add('cn_packet_count','Packet segmentation','cn.networking',F('Payload bytes',hi=100)+F('Maximum payload per packet'),'Packets needed for {0} bytes if each carries at most {1} bytes?',lambda a,b:(a+b-1)//b,'A partially filled last packet still counts.','Round division upward.',lambda a,b:a//b,[25,8],4)
add('cn_stop_wait','Stop-and-wait utilization','cn.protocols',F('Transmit time','Round-trip wait'),'Send one packet for {0} ms, then wait {1} ms before next send. Cycle duration?',lambda a,b:a+b,'The cycle includes transmission and waiting.','Add both non-overlapping durations.',lambda a,b:a,[3,7],10,'ms')
add('se_equivalence','Equivalence partition boundaries','se.testing',F('Lower bound','Width'),'Accepted integers are {0} through {0}+{1} inclusive. Number of accepted integers?',lambda a,b:b+1,'Inclusive intervals include both endpoints.','Subtract bounds then add one.',lambda a,b:b,[3,5],6)
add('git_commit_count','Git branch reachability','git.branches',F('Shared commits','Branch-only commits'),'A branch has {0} shared ancestors and {1} additional commits in a linear history. Reachable commits?',lambda a,b:a+b,'A branch points to a commit and reaches its ancestors.','Count shared history and new commits once.',lambda a,b:b,[3,4],7)
add('verbal_article','Indefinite article by sound','verbal.grammar',F('Word index (0 hour, 1 university, 2 apple, 3 book)',lo=0,hi=3),'For word index {0} (0 hour, 1 university, 2 apple, 3 book), choose article: 0 a, 1 an.',lambda i:int(i in (0,2)),'Use an before a vowel sound, not necessarily a vowel letter.','Say the first sound aloud.',lambda i:int(i in (1,2)),[0],1)

def model(f,p):
    q,rule,formula,hint,wrong,unit=RULES[f]; answer=rule(*p); err=wrong(*p)
    assert type(answer) is int
    prompt=q.format(*p)
    rows=[[n,v] for (n,_,_),v in zip(SPECS[f][3],p)]
    frames=[{'message':prompt+' '+hint,'headers':['Input','Value'],'rows':rows}, {'message':formula,'headers':['Principle','Strategy'],'rows':[[formula,hint]]}, {'message':f'{formula} For these inputs, the result is {answer} {unit}.','headers':['Result','Unit'],'rows':[[answer,unit]]}]
    trace=worked_trace(f,p)
    if trace:frames[1:2]=trace
    return dict(prompt=prompt,answer=answer,hint=hint,hypotheses={'alternative_calculation':err} if err!=answer else {},explanation=frames[-1]['message'],unit=unit,frames=frames)


def worked_trace(f,p):
    def frame(msg,heads,rows):return dict(message=msg,headers=heads,rows=rows)
    if f in ('apt_hcf','apt_lcm'):
        a,b=p;rows=[]
        while b:rows.append([a,b,a%b]);a,b=b,a%b
        return [frame('Repeat division until the remainder is zero.',['Dividend','Divisor','Remainder'],rows),frame('The last nonzero divisor is the HCF.',['HCF','Product'],[[a,p[0]*p[1]]])]
    if f in ('apt_cuboid','apt_surface'):
        a,b,c=p
        return [frame('Compare the three perpendicular face areas.',['Face','Area'],[['Width × height',a*b],['Width × depth',a*c],['Height × depth',b*c]]),frame('Each depth layer contains width × height unit squares.',['Layer','Cumulative volume'],[[i,i*a*b] for i in range(1,c+1)])]
    if f in ('dsa_fibonacci','dsa_stairs'):
        n=p[0];v=[0,1] if f=='dsa_fibonacci' else [1,1]
        while len(v)<=n:v.append(v[-1]+v[-2])
        return [frame('Compute each state from the previous two.',['Index','Value'],[[i,v[i]] for i in range(n+1)])]
    if f=='dsa_grid_paths':
        a,b=p;return [frame('Paths to a cell equal paths from its left and upper neighbours.',['Down / Right']+list(range(a+1)),[[y]+[comb(x+y,x) for x in range(a+1)] for y in range(b+1)])]
    if f=='dsa_knapsack':
        a,x,b,y,c=p;return [frame('Reject overweight subsets before comparing values.',['Subset','Weight','Value','Feasible'],[['None',0,0,True],['A',a,x,a<=c],['B',b,y,b<=c],['Both',a+b,x+y,a+b<=c]])]
    if f=='dsa_inversions':
        return [frame('Compare all pairs with increasing indices.',['i','j','Left','Right','Inversion'],[[i,j,p[i],p[j],p[i]>p[j]] for i in range(len(p)) for j in range(i+1,len(p))])]
    if f in ('dsa_frequency','dsa_distinct','sql_distinct'):
        return [frame('Group equal values and count occurrences.',['Value','Count'],sorted(Counter(p).items()))]
    if f=='apt_dice':
        return [frame('Mark ordered outcomes matching the target sum.',['Die 1 / Die 2']+list(range(1,7)),[[a]+[int(a+b==p[0]) for b in range(1,7)] for a in range(1,7)])]
    if f=='apt_ap_sum':
        a,d,n=p;return [frame('Generate the progression and accumulate its terms.',['Term','Value','Running sum'],[[i+1,a+i*d,(i+1)*(2*a+i*d)//2] for i in range(n)])]
    if f=='python_range':
        n,k=p;return [frame('Generate indices strictly below the stop.',['Position','Value'],list(enumerate(range(0,n,k))))]
    if f=='apt_permutation':
        n,k=p;return [frame('Available choices decrease after each selection.',['Slot','Choices','Arrangements'],[[i,n-i+1,perm(n,i)] for i in range(1,k+1)])]
    if f=='dsa_tree_nodes':
        return [frame('Every full level doubles in size.',['Level','Nodes','Total'],[[i,2**(i-1),2**i-1] for i in range(1,p[0]+1)])]
    return []
