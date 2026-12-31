import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {engineNames,runLab} from './engines.mjs';
import {traceFrames,reconstructionOrder,evaluateReconstruction,defaultInputs} from './lesson-state.mjs';
const catalog=JSON.parse(readFileSync(new URL('./catalog.json',import.meta.url),'utf8'));
const r=(name,v)=>runLab(name,v).result;
const expected={scan:2,frequency:{'1':1,'2':1,'4':2},prefix:8,difference:[0,3,1,1,-2],twoSum:[0,1],twoPointers:[1,2],fixedWindow:8,variableWindow:3,kadane:6,binary:3,insertion:[1,2,4,5],mergeSort:[1,2,3,4],quickSort:[1,2,4,4,5],counting:[0,1,2,2],stack:true,nextGreater:[3,3,null,null],windowMax:[4,5,5],intervals:[[1,5],[7,8]],activity:[[0,2],[2,3],[3,4]],sweep:2,subsets:[[],[1],[2],[1,2],[3],[1,3],[2,3],[1,2,3]],bfs:{order:[0,1,2,3,4],distance:[0,1,1,2,2]},dfs:[0,1,3,2,4],topo:[0,1,2,3],dijkstra:[0,3,1,6],unionFind:[0,0,0,3,3],stairs:8,knapsack:9,coins:2,lcs:2,lis:3,edit:1,grid:6,gcd:{gcd:6,lcm:144},sieve:[2,3,5,7,11,13,17,19],bits:2,mod:3,kmp:[0,2],page:{faults:3,frames:[2,3]},schedule:{completion:[5,7,8],waiting:[0,5,7]},subnet:{network:'192.0.2.64',last:'192.0.2.127',total:64},percent:96,weighted:68,work:3,directions:{x:4,y:3,distance:5},truth:false,loop:[0,1,2,3,4],aggregate:11,sqlFilter:[[2,40],[3,50]],sqlGroup:[[1,2,30]],sqlJoin:[[1,1],[2,null]]};
for(const name of Object.keys(expected)){test(`catalog default ${name}`,()=>{assert.ok(catalog[name]);assert.ok(Object.hasOwn(expected,name));const out=runLab(name,defaultInputs(catalog[name]));assert.deepEqual(out.result,expected[name]);assert.ok(out.frames.length>=1&&out.frames.length<=600);assert.ok(out.frames.every(f=>typeof f.title==='string'&&typeof f.detail==='string'&&Array.isArray(f.cells)));assert.doesNotThrow(()=>JSON.stringify(out));});}
const cases=[
 ['scan not found','scan',{values:'1,2',target:'3'},-1],
 ['single negative Kadane','kadane',{values:'-5,-2,-8'},-2],
 ['two-sum duplicate','twoSum',{values:'4,4',target:'8'},[0,1]],
 ['two-sum no reused index','twoSum',{values:'4',target:'8'},null],
 ['two-pointer absent','twoPointers',{values:'1,2,3',target:'9'},null],
 ['binary missing','binary',{values:'1,2,4',target:'3'},-1],
 ['binary singleton','binary',{values:'7',target:'7'},0],
 ['prefix singleton','prefix',{values:'-7',left:'0',right:'0'},-7],
 ['difference boundary','difference',{n:'1',updates:'0:0:-4'},[-4]],
 ['fixed window negative','fixedWindow',{values:'-8,-1,-3',k:'2'},-4],
 ['variable window none','variableWindow',{values:'2,3',k:'0'},0],
 ['variable window zeros','variableWindow',{values:'0,0',k:'0'},2],
 ['empty bracket string','stack',{text:''},true],
 ['mismatched brackets','stack',{text:'([)]'},false],
 ['unclosed brackets','stack',{text:'(('},false],
 ['strict next greater','nextGreater',{values:'2,2,4'},[4,4,null]],
 ['sliding max ties','windowMax',{values:'2,2,1',k:'2'},[2,2]],
 ['touching intervals closed','intervals',{intervals:'1:2,2:4'},[[1,4]]],
 ['touching intervals half-open','sweep',{intervals:'1:2,2:4'},1],
 ['empty subsets','subsets',{values:''},[[]]],
 ['disconnected BFS','bfs',{n:'3',edges:'0:1',start:'0'},{order:[0,1],distance:[0,1,null]}],
 ['cyclic topo','topo',{n:'2',edges:'0:1,1:0'},null],
 ['disconnected dijkstra','dijkstra',{n:'3',edges:'0:1:2',start:'0'},[0,2,null]],
 ['stairs zero','stairs',{n:'0'},1],
 ['zero-capacity knapsack','knapsack',{capacity:'0',items:'2:4'},0],
 ['knapsack no repeated item','knapsack',{capacity:'4',items:'2:5'},5],
 ['unreachable coins','coins',{coins:'2',amount:'3'},null],
 ['zero amount','coins',{coins:'2',amount:'0'},0],
 ['empty LCS','lcs',{a:'',b:'abc'},0],
 ['empty edit','edit',{a:'',b:'abc'},3],
 ['strict LIS','lis',{values:'2,2,2'},1],
 ['grid one row','grid',{rows:'1',cols:'5'},1],
 ['gcd with zero','gcd',{a:'0',b:'12'},{gcd:12,lcm:0}],
 ['sieve small','sieve',{n:'2'},[2]],
 ['negative mathematical modulo','mod',{a:'-7',b:'3'},2],
 ['KMP overlaps','kmp',{text:'aaaa',pattern:'aa'},[0,1,2]],
 ['page LRU','page',{capacity:'2',refs:'1,2,1,3',policy:'LRU'},{faults:3,frames:[1,3]}],
 ['round robin','schedule',{bursts:'5,3',policy:'RR',quantum:'2'},{completion:[8,7],waiting:[3,4]}],
 ['SJF','schedule',{bursts:'5,2,1',policy:'SJF',quantum:'2'},{completion:[8,3,1],waiting:[3,1,0]}],
 ['IPv4 /0','subnet',{ip:'255.255.255.255',prefix:'0'},{network:'0.0.0.0',last:'255.255.255.255',total:4294967296}],
 ['IPv4 /32','subnet',{ip:'192.0.2.4',prefix:'32'},{network:'192.0.2.4',last:'192.0.2.4',total:1}],
 ['full discount','percent',{base:'80',rates:'-100'},0],
 ['drain rates','work',{a:'3',b:'6',mode:'drain'},6],
 ['Boolean XOR','truth',{a:'true',b:'true',op:'XOR'},false],
 ['descending range','loop',{start:'5',stop:'0',step:'-2'},[5,3,1]],
 ['negative max accumulator','aggregate',{values:'-3,-1',op:'maximum'},-1],
 ['full outer join','sqlJoin',{left:'1,2',right:'2,3',mode:'FULL'},[[1,null],[2,2],[null,3]]],
 ['duplicate join multiplicity','sqlJoin',{left:'1,1',right:'1,1',mode:'INNER'},[[1,1],[1,1],[1,1],[1,1]]],
 ['empty right table','sqlJoin',{left:'1,2',right:'',mode:'LEFT'},[[1,null],[2,null]]],
];for(const [title,name,input,out] of cases)test(title,()=>assert.deepEqual(r(name,input),out));
const rejects=[['scan',{values:'',target:'1'}],['binary',{values:'2,1',target:'2'}],['prefix',{values:'1,2',left:'1',right:'0'}],['difference',{n:'2',updates:'0:2:1'}],['variableWindow',{values:'1,-1',k:'3'}],['fixedWindow',{values:'1,2',k:'0'}],['counting',{values:'-1,2'}],['intervals',{intervals:'5:1'}],['dijkstra',{n:'2',edges:'0:1:-1',start:'0'}],['coins',{coins:'0,1',amount:'4'}],['gcd',{a:'0',b:'0'}],['mod',{a:'5',b:'0'}],['kmp',{text:'a',pattern:''}],['schedule',{bursts:'2,3',policy:'RR',quantum:'0'}],['subnet',{ip:'256.1.1.1',prefix:'24'}],['work',{a:'5',b:'2',mode:'drain'}],['truth',{a:'bad',b:'false',op:'OR'}],['loop',{start:'0',stop:'4',step:'0'}],['weighted',{items:'2:0'}],['directions',{moves:'N:3:4'}]];for(const [name,input] of rejects)test(`reject invalid ${name}`,()=>assert.throws(()=>runLab(name,input)));
test('sort engines agree with numeric order on many deterministic arrays',()=>{let x=123456789;for(let i=0;i<80;i++){const a=Array.from({length:i%12+1},()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x%21-10});const expected=[...a].sort((a,b)=>a-b);for(const name of ['insertion','mergeSort','quickSort'])assert.deepEqual(r(name,{values:a.join(',')}),expected)}});
test('Kadane agrees with brute force across deterministic cases',()=>{let x=123;for(let i=0;i<60;i++){const a=Array.from({length:i%8+1},()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x%17-8});let best=-Infinity;for(let l=0;l<a.length;l++){let s=0;for(let j=l;j<a.length;j++){s+=a[j];best=Math.max(best,s)}}assert.equal(r('kadane',{values:a.join(',')}),best)}});
test('frame snapshots remain unchanged after later steps',()=>{const out=runLab('insertion',{values:'3,2,1'});assert.deepEqual(out.frames[0].cells.map(c=>c.value),[3,2,1]);assert.deepEqual(out.result,[1,2,3])});
test('fixed window shows removal before addition, without updating the best on an incomplete window',()=>{
 const out=runLab('fixedWindow',{values:'-8,-1,-3',k:'2'});
 assert.equal(out.result,-4);
 assert.equal(out.frames.length,3);
 assert.match(out.frames[0].detail,/sum -9; best -9/i);
 assert.match(out.frames[1].detail,/-9 - \(-8\) = -1/);
 assert.match(out.frames[1].detail,/incomplete; best remains -9/i);
 assert.deepEqual(out.frames[1].cells.filter(c=>c.active).map(c=>c.label),['1']);
 assert.match(out.frames[2].detail,/-1 \+ \(-3\) = -4/);
 assert.deepEqual(out.frames[2].cells.filter(c=>c.active).map(c=>c.label),['1','2']);
});
test('fixed-window results and transitions match brute force for bounded signed inputs',()=>{
 let seed=21;
 for(let length=1;length<=12;length++){
  const values=Array.from({length},()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%21-10});
  for(let k=1;k<=length;k++){
   const out=runLab('fixedWindow',{values:values.join(','),k:String(k)});
   const sums=Array.from({length:length-k+1},(_,i)=>values.slice(i,i+k).reduce((sum,v)=>sum+v,0));
   assert.equal(out.result,Math.max(...sums));
   assert.equal(out.frames.length,1+2*(length-k));
   for(let i=0;i<sums.length;i++){
    const frame=out.frames[i===0?0:2*i];
    assert.equal(frame.cells.filter(c=>c.active).length,k);
    assert.ok(frame.detail.includes(`= ${sums[i]}`)||i===0&&frame.detail.includes(`sum ${sums[i]}`));
   }
  }
 }
});
test('trace/reconstruction controls are deterministic and unscored',()=>{assert.equal(traceFrames({trace:['A','B']}).length,2);const order=reconstructionOrder(4,'plan.c.001');assert.deepEqual([...order].sort(),[0,1,2,3]);assert.equal(evaluateReconstruction(order,4),false);assert.equal(evaluateReconstruction([0,1,2,3],4),true)});
