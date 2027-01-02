// Bounded public Git/software engineering exercises. Not operational deployment or database evidence.
function whole(v,min,max){const n=Number(v);if(String(v).trim()===''||!Number.isSafeInteger(n)||n<min||n>max)throw Error('Use a whole number between '+min+' and '+max+'.');return n;}
function choice(v,opts){const s=String(v).trim().toLowerCase();if(!opts.includes(s))throw Error('Choose '+opts.join(' or ')+'.');return s;}
function tuple(v,n){const a=String(v).split(',').map(x=>x.trim());if(a.length!==n||a.some(x=>!x))throw Error('Enter '+n+' comma-separated values.');return a;}
const pair=v=>tuple(v,2),triple=v=>tuple(v,3);
const subjects={a:'init',b:'validate',c:'tests'};
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value)}))});
const trace=(title,before,detail,after,result)=>({frames:[step(title,'Inspect the bounded fixture before the operation.',before),step('Observe outcome',detail,after)],result});
export const gitSeModels={
 gitSe009(input){
  const checks=choice(input.checks,['pass','fail']),review=choice(input.review,['approved','pending']);
  const next=checks==='fail'?'investigate failures':review==='pending'?'await review':'eligible under fixture policy';
  return {frames:[step('Inspect the proposed change','A pull request is a review and discussion workflow around commits; it is not itself a commit or proof of correctness.',{Checks:checks,Review:review}),step('Choose the next step',checks==='fail'?'Investigate the failed checks and update the change before proceeding.':review==='pending'?'Passing checks do not replace the required review in this fixture.':'The fixture policy permits integration; actual repository rules still govern.',{Next:next})],result:next};
 },
 gitSe011(input){
  const mode=choice(input.mode,['soft','mixed','hard']);
  const index=mode==='soft'?'staged':'old',work=mode==='hard'?'old':'edited';
  return {frames:[step('Inspect local state','The fixture has a newer HEAD, a staged snapshot and a further working-tree edit.',{HEAD:'new',Index:'staged','Working tree':'edited'}),step('Reset to the older commit',mode==='soft'?'Soft moves HEAD and preserves the index and working files.':mode==='mixed'?'Mixed moves HEAD and resets the index; working files stay as they were.':'Hard moves HEAD and resets the index and tracked working files, discarding the fixture’s tracked edits.',{HEAD:'old',Index:index,'Working tree':work})],result:`old, ${index}, ${work}`};
 },
 gitSe010(input){
  const outcome=choice(input.outcome,['clean','conflict']);
  return {frames:[step('Inspect published history','Commit B introduced the change; later commit C remains in the published history.',{History:'A → B → C',Head:'C'}),step('Apply the inverse change',outcome==='clean'?'A successful revert adds a new commit R after C; the old commits remain reachable.':'The inverse change conflicts with later work. Resolve the conflict before completing the revert.',{History:outcome==='clean'?'A → B → C → R':'A → B → C',State:outcome==='clean'?'new commit':'conflict'})],result:outcome==='clean'?'new commit':'conflict'};
 },
 gitSe008(input){
  const action=choice(input.action,['inspect','fetch']);
  return {frames:[step('Inspect local and remote references','The remote has advanced to B since the last fetch; local main and origin/main still point to A.',{'Remote main':'B','origin/main':'A','local main':'A'}),step(action==='fetch'?'Fetch remote changes':'Keep the current references',action==='fetch'?'Fetch updates the remote-tracking reference. It does not merge B into local main.':'No fetch has occurred; the remote-tracking reference may be stale.',{'Remote main':'B','origin/main':action==='fetch'?'B':'A','local main':'A'})],result:action==='fetch'?'B':'A'};
 },
 gitSe007(input){
  const stage=choice(input.stage,['inspect','edit','stage','complete']);
  const frames=[step('Inspect conflicting edits','Git cannot automatically reconcile these overlapping changes. Decide which behavior is intended before editing.',{Base:'limit=10',Ours:'limit=12',Theirs:'limit=15',State:'unmerged'})];
  if(stage!=='inspect')frames.push(step('Edit a resolution','The fixture selects limit=15 after reviewing the intended behavior. Editing alone does not stage the resolution.',{File:'limit=15',Index:'unmerged'}));
  if(stage==='stage'||stage==='complete')frames.push(step('Stage the resolved file','Staging records the chosen resolution in the index; run relevant checks before completing the merge.',{Index:'resolved',Checks:'required'}));
  if(stage==='complete')frames.push(step('Complete the merge','This fixture assumes checks passed and all conflicts are resolved. Completing the merge records both parents.',{Parents:'ours, theirs',State:'merge complete'}));
  return {frames,result:stage==='inspect'||stage==='edit'?'unmerged':stage==='stage'?'staged':'merge complete'};
 },
 gitSe006(input){
  const outcome=choice(input.outcome,['clean','conflict']);
  const clean=outcome==='clean';
  return {frames:[step('Inspect diverged local history','Feature commit F originally has parent A; main has advanced to B.',{Main:'B',Feature:'F','Original parent':'A'}),step('Replay feature onto main',clean?'The replay produces a replacement commit F-prime with parent B. Rewriting commits already shared with others requires coordination.':'The replay pauses for conflict resolution; completion is not yet established.',{Main:'B',Feature:clean?'F-prime':'replay paused',Parent:clean?'B':'pending'})],result:clean?'replacement commit':'conflict'};
 },
 gitSe005(input){
  const history=choice(input.history,['linear','diverged']);
  const diverged=history==='diverged';
  return {frames:[step('Inspect branch ancestry',diverged?'Main and feature each contain a commit absent from the other branch.':'Main is an ancestor of feature.',{Main:diverged?'B':'A',Feature:'C',Common:'A'}),step('Integrate feature',diverged?'A successful non-fast-forward merge creates a commit with both tips as parents.':'A fast-forward can move main to C without creating a merge commit.',{Main:diverged?'M':'C',Parents:diverged?'B, C':'A',Feature:'C'})],result:diverged?'merge commit':'fast-forward'};
 },
 gitSe004(input){
  const action=choice(input.action,['create','commit']);
  const frames=[step('Start from shared history','Both branch names initially refer to the same existing commit; no file history is copied.',{main:'A',feature:'A'}),step(action==='commit'?'Commit on feature':'Create feature branch',action==='commit'?'The checked-out feature branch advances to B, whose parent is A. Main still points to A.':'The new feature name points to the same commit as main.',{main:'A',feature:action==='commit'?'B':'A',parent:action==='commit'?'A':'unchanged'})];
  return {frames,result:action==='commit'?'B':'A'};
 },
 gitSe003(input){
  const first=String(input.first??'').trim(),second=String(input.second??'').trim();
  if(!first||!second||first===second||first.includes('\n')||second.includes('\n'))throw Error('Enter two distinct, nonempty single-line snapshots.');
  return {frames:[step('Create the first local commit','The staged snapshot becomes a commit whose parent is the previous HEAD.',{Commit:'A',Snapshot:first,Parent:'previous HEAD',Remote:'unchanged'}),step('Create the second local commit','The next commit records its own snapshot and points to the first commit as its parent. A separate push is needed to publish it.',{Commit:'B',Snapshot:second,Parent:'A',Remote:'unchanged'})],result:'A'};
 },
 gitSe001(input){
  const operation=choice(input.operation,['edit','stage','commit']),base=String(input.base??'').trim(),edited=String(input.edited??'').trim();
  if(!base||!edited||base===edited||base.includes('\n')||edited.includes('\n'))throw Error('Enter two distinct, nonempty single-line file snapshots.');
  const state=operation==='edit'?{head:base,index:base,work:edited}:operation==='stage'?{head:base,index:edited,work:edited}:{head:edited,index:edited,work:edited};
  const staged=state.head!==state.index,unstaged=state.index!==state.work;
  const detail=operation==='edit'?'Editing changes the working tree only; the index and current commit stay unchanged.':operation==='stage'?'Staging copies the working snapshot into the index; HEAD remains the previous commit.':'Committing records the staged snapshot in HEAD; no remote publication occurs.';
  const outcome=staged&&unstaged?'staged and unstaged changes':staged?'staged change, not committed':unstaged?'unstaged change only':'clean local commit; remote unchanged';
  return {frames:[step('Inspect the current commit','The file starts with the same snapshot at HEAD, in the index and in the working tree.',{HEAD:base,Index:base,'Working tree':base,Remote:'unchanged'}),step(operation==='edit'?'Edit the working file':operation==='stage'?'Stage the edited snapshot':'Commit the staged snapshot',detail,{HEAD:state.head,Index:state.index,'Working tree':state.work,'Staged change':staged?'yes':'no','Unstaged change':unstaged?'yes':'no',Remote:'unchanged'})],result:outcome};
 },
 gitSe013(input){const [h,i,w]=triple(input.state); return trace('Working-tree diff',{'HEAD':h,Index:i,Working:w},'git diff compares index to working tree, not HEAD.',{Before:i,After:w},i===w?'clean':'changed');},
 gitSe014(input){const [h,i,w]=triple(input.state); return trace('Staged diff',{HEAD:h,Index:i,Working:w},'git diff --cached compares HEAD to index.',{Before:h,After:i},h===i?'clean':'changed');},
 gitSe015(input){const v=choice(input.state,['a','b','c']),ids=['a','b','c'],out=ids.slice(0,ids.indexOf(v)+1).reverse(); return trace('Select reference',{Start:v},'Walk reachable parents from selected commit.',{History:out.map(x=>x+':'+subjects[x]).join(' → ')},out.join(','));},
 gitSe016(input){const v=choice(input.state,['a','b','c']); return trace('Resolve object',{Commit:v,Subject:subjects[v]},'git show inspects selected commit and its patch.',{Parent:({a:'none',b:'a',c:'b'})[v],Patch:({a:'+ README',b:'+ validate()',c:'+ validation test'})[v]},subjects[v]);},
 gitSe017(input){const n=whole(input.state,1,3),v=['a','b','c'][n-1]; return trace('Select current line',{Line:n,Text:['header','validate()','test()'][n-1]},'Blame traces last recorded change; it does not assign fault.',{Commit:v,Subject:subjects[v]},v);},
 gitSe018(input){let lo=0,hi=15; const bad=whole(input.state,1,15),frames=[step('Known endpoints','Assume a stable monotone test signal.',{Good:lo,Bad:hi})];while(hi-lo>1){const m=Math.floor((lo+hi)/2),fails=m>=bad;if(fails)hi=m;else lo=m;frames.push(step('Test midpoint','Retain interval between known good and bad.',{Revision:m,Verdict:fails?'bad':'good',Good:lo,Bad:hi}));}return {frames,result:hi};},
 gitSe019(input){const m=choice(input.state,['tracked','include-untracked']);return trace('Inspect local modifications',{Tracked:1,Untracked:1},'Default stash saves tracked changes; -u includes untracked files.',{Stashed:m==='tracked'?1:2,RemainingUntracked:m==='tracked'?1:0},m==='tracked'?1:2);},
 gitSe020(input){const v=choice(input.state,['a','b','c']);return trace('Create v1.0.0',{Target:v},'A tag names the selected object; branch movement does not advance it.',{Branch:'c',Tag:v},v);},
 gitSe021(input){const v=choice(input.state,['approved','pending']);return trace('Feature branch',{Main:'a',Feature:'b',Review:v},'Merge and remove branch after review under this policy.',{Main:v==='approved'?'b':'a',Feature:v==='approved'?'deleted':'b'},v==='approved'?'merged':'pending');},
 gitSe022(input){const v=choice(input.state,['yes','no']);return trace('Separate release lineage',{Main:'c',Release:'a'},'Apply approved compatibility fix to release branch, not unrelated new feature.',{Main:'c',Release:v==='yes'?'a-fix':'a'},v==='yes'?'a-fix':'a');},
 gitSe023(input){const v=choice(input.state,['pass','fail']);return trace('Small integration',{Trunk:'a',Change:'b',Checks:v},'Integrate frequently only through required checks.',{Trunk:v==='pass'?'b':'a'},v==='pass'?'integrated':'blocked');},
 gitSe024(input){const [f,c]=pair(input.state),flag=choice(f,['on','off']),cohort=choice(c,['selected','other']),enabled=flag==='on'&&cohort==='selected';return trace('Deployed code',{Flag:f,Cohort:c},'Runtime flag is independent of installation.',{Visible:enabled},enabled?'visible':'hidden');},
 gitSe025(input){const v=choice(input.state,['ancestor','diverged']);return trace('Inspect reachable history',{Target:'a',Source:v==='ancestor'?'a→b':'x→b'},'A fast-forward only moves a ref when target is an ancestor.',{NewCommit:'none',Target:v==='ancestor'?'b':'unchanged'},v==='ancestor'?'fast-forward':'not possible');},
 gitSe026(input){const v=choice(input.state,['clean','conflict']);return trace('Diverged histories',{Base:'a',Target:'b',Source:'c'},'A successful normal merge records both parents; conflict needs resolution first.',{Parents:v==='clean'?'b,c':'pending',Head:v==='clean'?'m':'b'},v==='clean'?2:0);},
 gitSe027(input){const v=choice(input.state,['clean','conflict']);return trace('Select patch',{Source:'h',Current:'r'},'Apply the source change, not its entire history; new parent is r.',{Head:v==='clean'?'h-prime':'r',Parent:v==='clean'?'r':'pending'},v==='clean'?'new commit':'conflict');},
 gitSe028(input){const v=choice(input.state,['clean','local-edits']);return trace('Merge in progress',{Head:'b',Conflicts:1,PreMerge:v},'git merge --abort attempts restoration; unrelated local edits complicate it.',{Restoration:v==='clean'?'expected clean pre-merge':'not guaranteed'},v==='clean'?'restored':'inspect manually');},
 gitSe029(input){const n=whole(input.state,0,120);return trace('Boundary contract',{Minimum:18,Age:n},'Exercise 17, 18 and 19 to distinguish >= from >.',{Eligible:n>=18},n>=18?'eligible':'ineligible');},
 gitSe030(input){const n=whole(input.state,0,100),r=n===0?'empty':n<8?'short':'valid length';return trace('Length partitions',{Length:n},'Choose one representative per partition plus boundaries.',{Partition:r},r);},
 gitSe031(input){const v=choice(input.state,['found','missing']);return trace('Inject stub',{Response:v},'Stub supplies a known response; not an interaction assertion.',{Service:v==='found'?'greet Ada':'not found'},v==='found'?'greet Ada':'not found');},
 gitSe032(input){const v=choice(input.state,['save','skip']),map=new Map();if(v==='save')map.set(1,'Ada');return trace('In-memory fake',{Action:v},'The fake maintains state across calls; not evidence of database persistence.',{Lookup:map.get(1)??'missing'},map.get(1)??'missing');},
 gitSe033(input){const v=choice(input.state,['real','mocked']);return trace('Component boundary',{HTTP:'write',Repository:v},'A real integration check needs actual persistence and readback; mocks do not prove this.',{Evidence:v==='real'?'requires execution':'unit only'},v==='real'?'requires execution':'unit only');},
 gitSe034(input){const keys=input.state.split(',').map(x=>x.trim()),missing=['id','name'].filter(x=>!keys.includes(x));return trace('Consumer agreement',{Required:'id,name',Provided:keys.join(',')},'Check required field presence; types and semantics need additional tests.',{Missing:missing.join(',')||'none'},missing.length?'fails':'passes');},
 gitSe035(input){const v=choice(input.state,['nullable','required']);return trace('Old row fixture',{Row:'id=1',NewColumn:v},'Existing rows need a valid value or permitted null. Real migration requires database verification.',{Expected:v==='nullable'?'preserved':'blocked'},v==='nullable'?'preserved':'blocked');},
 gitSe036(input){const v=choice(input.state,['success','fail']);return trace('Begin modeled transaction',{A:100,B:40},'After debit, failure rolls back all changes. Actual DB rollback must be tested separately.',{A:v==='success'?80:100,B:v==='success'?60:40},v==='success'?'80,60':'100,40');},
 gitSe037(input){const v=choice(input.state,['persisted','lost']);return trace('Journey observation',{SignIn:'ok',Lesson:'finished'},'Reload checks progress persistence; real E2E requires the running interface.',{ReloadProgress:v},v==='persisted'?'passes':'fails');},
 gitSe038(input){const a=triple(input.state).map(x=>choice(x,['pass','fail'])),n=a.filter(x=>x==='fail').length;return trace('Smoke checklist',{Health:a[0],Login:a[1],Route:a[2]},'Quick critical-path check does not replace deeper suites.',{Failures:n},n);},
 gitSe039(input){const v=choice(input.state,['idempotent','duplicate']);return trace('Replay incident fixture',{Requests:2,Key:'payment-1'},'Regression asserts one payment record for duplicate key.',{Records:v==='idempotent'?1:2},v==='idempotent'?'passes':'fails');},
 gitSe040(input){const n=whole(input.state,0,1000);return trace('Fixed sleep fixture',{Wait:100,Completion:n},'A timing-dependent assertion may fail if completion is later; wait for observable state with a bound.',{Ready:n<=100},n<=100?'passes':'fails');},
 gitSe041(input){const v=choice(input.state,['missing','present']);return trace('Red phase',{Age:17,Expected:'reject'},'A focused test should fail for missing behavior, not a broken runner.',{Actual:v==='missing'?'accept':'reject'},v==='missing'?'fails':'passes');},
 gitSe042(input){const n=whole(input.state,0,120),fails=[17,18,19].filter(x=>(x>=n)!==(x>=18));return trace('Green phase',{Threshold:n,Inputs:'17,18,19'},'Implement only the behavior needed; compare actual contract results.',{Failures:fails.join(',')||'none'},fails.length);},
 gitSe043(input){const v=choice(input.state,['same','changed']),a=[17,18,19],n=a.filter(x=>(x>=18)!==(v==='same'?x>=18:x>18)).length;return trace('Refactor behavior',{Before:'>=18',After:v==='same'?'>=18':'>18'},'Internal structure may change; observable results must stay stable.',{Differences:n},n);},
 gitSe044(input){const [b,d,e]=triple(input.state).map(x=>whole(x,0,1000)),actual=b+d;return {frames:[step('Arrange','Create fixture.',{Balance:b,Deposit:d}),step('Act','Apply one deposit.',{Actual:actual}),step('Assert','Check expected outcome.',{Expected:e,Actual:actual})],result:actual===e?'passes':'fails'};},
 gitSe045(input){const a=pair(input.state).map(x=>choice(x,['pass','fail'])),ok=a.every(x=>x==='pass');return trace('CI checks',{Build:a[0],Tests:a[1]},'Configured checks must succeed before accepted integration.',{Gate:ok?'open':'closed'},ok?'open':'blocked');},
 gitSe046(input){const [c,a]=pair(input.state),ok=choice(c,['pass','fail'])==='pass',approved=choice(a,['approved','pending'])==='approved';return trace('Delivery pipeline',{Checks:c,Approval:a},'Verified artifacts can be deployable without being deployed.',{State:!ok?'blocked':approved?'eligible for deployment':'awaits approval'},!ok?'blocked':approved?'eligible':'awaits approval');},
 gitSe047(input){const v=choice(input.state,['pass','fail']);return trace('Automatic policy',{Gates:v},'Automatic rollout still requires all configured gates; this is a model, not actual deployment.',{Decision:v==='pass'?'rollout eligible':'blocked'},v==='pass'?'eligible':'blocked');},
 gitSe048(input){const [a,b]=pair(input.state);return trace('Artifact promotion',{Tested:a,Proposed:b},'Promote identical immutable build output, not a rebuilt artifact.',{Same:a===b},a===b?'matches':'mismatch');},
 gitSe049(input){const n=whole(input.state,0,20);return trace('Image template',{Image:'app:v1'},'Each container instance has independent writable state.',{Containers:n,Images:1},n);},
 gitSe050(input){const v=choice(input.state,['volume','writable-layer']);return trace('Container removal',{Storage:v,Record:'saved'},'A retained named volume is independent of the disposable container layer.',{Record:v==='volume'?'retained':'lost'},v==='volume'?'retained':'lost');},
 gitSe051(input){const v=choice(input.state,['multi','single']),n=50+20+(v==='single'?200:0);return trace('Build and runtime stages',{SDK:200,Artifact:20,Runtime:50},'Copy only required build output into runtime; illustrative additive sizes, not measured.',{FinalMB:n},n);},
 gitSe052(input){const v=choice(input.state,['runtime','baked']);return trace('Configuration boundary',{Source:v},'Use secure runtime secret injection; never put secrets in image layers.',{ImageContainsSecret:v==='baked'},v==='runtime'?'not baked':'exposed in image');},
 gitSe053(input){const v=choice(input.state,['pass','fail']);return trace('Parallel environments',{Active:'blue',Candidate:'green',Checks:v},'Switch only after checks; rollback still requires data compatibility.',{Traffic:v==='pass'?'green':'blue'},v==='pass'?'green':'blue');},
 gitSe054(input){const n=whole(input.state,0,100);return trace('Canary cohort',{Total:1000,Percent:n},'Observe metrics before increasing exposure; percentages are model allocations.',{New:10*n,Old:1000-10*n},10*n);},
 gitSe055(input){const n=whole(input.state,1,10);return trace('Rolling replacement',{HealthyBefore:10,Batch:n},'During batch replacement availability falls by batch size; wait for healthy replacements.',{MinimumHealthy:10-n,Batches:Math.ceil(10/n)},10-n);},
};
