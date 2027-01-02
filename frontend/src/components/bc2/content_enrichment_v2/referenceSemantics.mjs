// Bounded teaching models. Source lines are generated from the same validated
// inputs and are independently tested against Python and Java. Frames are not
// an observed AST trace and carry no mastery evidence.
function integer(value,label,min,max){
 if(typeof value==='string'&&!value.trim())throw Error('Enter '+label+'.');
 const n=Number(value);
 if(!Number.isSafeInteger(n)||n<min||n>max)throw Error(label+' must be a whole number from '+min+' to '+max+'.');
 return n;
}
const frame=(title,detail,line,cells,headers,rows)=>({title,detail,source_line:line,cells:Object.entries(cells).map(([label,value])=>({label,value:String(value)})),headers,rows});
const list=values=>'['+values.join(', ')+']';
function comprehension(input){
 const stop=integer(input.stop,'Exclusive stop',0,32),filter=String(input.filter);
 if(!['even','odd','all'].includes(filter))throw Error('Choose even, odd, or all.');
 const predicate=filter==='all'?'True':`x % 2 == ${filter==='even'?0:1}`;
 const source=`result = [
    x*x
    for x in range(${stop})
    if ${predicate}
]
print(result)`;
 const result=[],frames=[frame('Start with an empty result','The comprehension evaluates one source value at a time.',1,{result:'[]'},['x','Filter','Result'],[])];
 for(let x=0;x<stop;x++){
  const keep=filter==='all'||x%2===(filter==='even'?0:1);
  frames.push(frame('Visit '+x,'Test the filter before computing the square.',4,{x,condition:keep,result:list(result)},['x','Filter','Result'],[[x,keep?'keep':'skip',list(result)]]));
  if(keep){
   result.push(x*x);
   frames.push(frame('Append '+x*x,'Only a retained input contributes its squared value.',2,{x,result:list(result)},['x','Square','Result'],[[x,x*x,list(result)]]));
  }
 }
 frames.push(frame('Read the resulting list','Order is preserved; skipped inputs never appear in the result.',6,{result:list(result)},['Output'],[[list(result)]]));
 return {source,frames,result};
}
function defaults(input){
 const mode=String(input.mode);
 if(!['shared','fresh'].includes(mode))throw Error('Choose shared or fresh.');
 const raw=String(input.values).trim().split(',');
 if(raw.length>8)throw Error('Use at most eight calls.');
 const calls=raw.map(value=>integer(value,'Call value',-100,100));
 const shared=mode==='shared';
 const lines=shared?['def add(x, items=[]):','    items.append(x)','    return items']:['def add(x, items=None):','    if items is None:','        items = []','    items.append(x)','    return items'];
 const beginCalls=lines.length+1;
 calls.forEach(x=>lines.push(`print(add(${x}))`));
 const frames=[frame('Define the function',shared?'The default list is created once when the function is defined.':'None is the default; a list is created inside each omitted-argument call.',1,{default:shared?'list A':'None'},['Name','Object'],[['default',shared?'A: []':'None']])];
 let stored=[];
 for(let i=0;i<calls.length;i++){
  const id=shared?'A':String.fromCharCode(65+i);
  if(!shared)stored=[];
  frames.push(frame('Call '+(i+1),shared?'The omitted argument binds items to the existing default list.':'The guard creates a new list for this call.',shared?beginCalls+i:3,{x:calls[i],items:id},['Reference','List contents'],[['items → '+id,list(stored)]]));
  stored.push(calls[i]);
  frames.push(frame('Append '+calls[i],'The append mutates the referenced list object.',shared?2:4,{x:calls[i],items:id,contents:list(stored)},['Reference','List contents'],[['items → '+id,list(stored)]]));
  frames.push(frame('Print call '+(i+1),'This is the list contents when print runs.',beginCalls+i,{output:list(stored)},['Output'],[[list(stored)]]));
 }
 return {source:lines.join('\n'),frames,result:[...stored]};
}
function javaPassByValue(input){
 const initial=integer(input.initial,'Initial value',-1000,1000),mutation=integer(input.mutation,'Mutation',-1000,1000),replacement=integer(input.replacement,'Replacement',-1000,1000);
 const source=`class Main {
    static void change(int[] a) {
        a[0] = ${mutation};
        a = new int[]{${replacement}};
    }
    public static void main(String[] args) {
        int[] x = {${initial}};
        change(x);
        System.out.println(x[0]);
    }
}`;
 const headers=['Reference','Object','Value'];
 const frames=[
  frame('Create the caller array','The caller variable x stores a reference to array A.',7,{x:'A','A[0]':initial},headers,[['x','A',initial]]),
  frame('Copy the reference into the parameter','Java passes the reference value by value. x and a refer to the same array.',8,{x:'A',a:'A','A[0]':initial},headers,[['x','A',initial],['a','A',initial]]),
  frame('Mutate through the parameter','The original array changes because both references identify A.',3,{x:'A',a:'A','A[0]':mutation},headers,[['x','A',mutation],['a','A',mutation]]),
  frame('Reassign only the local parameter','The new array B belongs to a; x still points to A.',4,{x:'A',a:'B','A[0]':mutation,'B[0]':replacement},headers,[['x','A',mutation],['a','B',replacement]]),
  frame('Return to the caller','The parameter goes out of scope; x is unchanged as a reference. Its element retains the mutation.',9,{x:'A','A[0]':mutation,output:mutation},headers,[['x','A',mutation]]),
 ];
 return {source,frames,result:mutation};
}
function pythonNames(input){
 const a=integer(input.initial,'Initial element',-1000,1000),b=integer(input.append,'Appended element',-1000,1000);
 const mode=String(input.mode);
 if(!['alias','copy'].includes(mode))throw Error('Choose alias or copy.');
 const alias=mode==='alias',target=alias?'A':'B';
 const source=`a = [${a}]\nb = ${alias?'a':'a.copy()'}\nb.append(${b})\nprint(a)`;
 const headers=['Name','Object identity','List contents'];
 const result=alias?[a,b]:[a];
 const frames=[
  frame('Create list A','The name a is bound to a list object.',1,{a:'A','A':list([a])},headers,[['a','A',list([a])]]),
  frame('Bind b',alias?'Assignment binds b to the same list; it does not copy the object.':'A shallow copy makes a second outer list.',2,{a:'A',b:target},headers,[['a','A',list([a])],['b',target,list([a])]]),
  frame('Append through b','Append mutates the list object that b references.',3,{a:'A',b:target,'a contents':list(result),'b contents':list([a,b])},headers,[['a','A',list(result)],['b',target,list([a,b])]]),
  frame('Print a','The name a still points to its original object.',4,{output:list(result)},headers,[['a','A',list(result)]]),
 ];
 const visual=(bound,mutated)=>({kind:'network',directed:true,nodes:[
  {id:'a',label:'a',x:65,y:65,status:'idle'},
  ...(bound?[{id:'b',label:'b',x:65,y:145,status:'idle'}]:[]),
  {id:'A',label:'A',x:280,y:65,status:mutated&&alias?'active':'idle'},
  ...(bound&&!alias?[{id:'B',label:'B',x:280,y:145,status:mutated?'active':'idle'}]:[]),
 ],edges:[{from:'a',to:'A'},...(bound?[{from:'b',to:target}]:[])]});
 frames.forEach((snapshot,index)=>{snapshot.visual=visual(index>0,index>1)});
 return {source,frames,result};
}

function javaStringHash(value){let hash=0;for(let i=0;i<value.length;i++)hash=(Math.imul(hash,31)+value.charCodeAt(i))|0;return hash;}
function javaHashLookup(input){
 const insert=String(input.insert),lookup=String(input.lookup),value=integer(input.value,'Stored value',-1000,1000);
 if(![insert,lookup].every(key=>/^[A-Za-z0-9_]{1,20}$/.test(key)))throw Error('Use 1–20 letters, digits or underscores in each key.');
 const equal=insert===lookup,ih=javaStringHash(insert),lh=javaStringHash(lookup),result=equal?value:null;
 const source=`import java.util.*;\nclass Main {\n    public static void main(String[] args) {\n        Map<String,Integer> m = new HashMap<>();\n        m.put(new String("${insert}"), ${value});\n        System.out.println(m.get(new String("${lookup}")));\n    }\n}`;
 const headers=['String object','Contents','String.hashCode()'];
 const stored=['A',insert,ih],query=['B',lookup,lh];
 const frames=[
  frame('Store the entry','A new String object A is a key. Its contents determine its String hash code.',5,{key:insert,hash:ih,value},headers,[stored]),
  frame('Create the lookup key','The lookup uses a distinct String object B, even when its contents are equal.',6,{key:lookup,hash:lh},headers,[stored,query]),
  frame('Compare hash codes',ih===lh?'Equal hash codes allow a possible match; they do not prove equality.':'Different String hash codes rule out equality.',6,{'stored hash':ih,'lookup hash':lh},headers,[stored,query]),
  frame('Compare contents',equal?'String.equals matches equal contents.':'Unequal contents are distinct keys, even in a hash collision.',6,{equals:equal},headers,[stored,query]),
  frame('Return lookup result',equal?'The matching entry supplies the stored value.':'No equal key is stored, so get returns null.',6,{output:result===null?'NULL':result},['Lookup','Result'],[[lookup,result===null?'NULL':result]]),
 ];
 return {source,frames,result};
}
function javaToolchain(input){
 const name=String(input.className??'').trim();
 if(!/^[A-Z][A-Za-z0-9]{0,19}$/.test(name))throw Error('Use a class name beginning with an uppercase letter, followed by letters or digits.');
 const mode=String(input.toolchain??'').trim();
 if(!['jdk','runtime'].includes(mode))throw Error('Choose jdk or runtime.');
 const compiled=mode==='jdk';
 const source=`javac ${name}.java\njava ${name}`;
 const frames=[
  frame('Start with Java source','A source file contains the class. This model assumes a valid matching public class.',1,{source:`${name}.java`,toolchain:mode},['Artifact','Available'],[[`${name}.java`,'yes']]),
  frame('Compile source',compiled?'The JDK provides javac, which translates source to class bytecode.':'A runtime-only installation does not supply the javac compiler.',1,{compiler:compiled?'available':'unavailable',bytecode:compiled?`${name}.class`:'not produced'},['Tool','Result'],[['javac',compiled?`${name}.class`:'unavailable']]),
  frame('Launch class',compiled?'The java launcher starts a JVM to load and execute the compiled class.':'Without an existing class file, this sequence cannot launch the class.',2,{launcher:'java',result:compiled?'launched':'not launched'},['Command','Result'],[[`java ${name}`,compiled?'launched':'not launched']]),
 ];
 return {source,frames,result:compiled?'launched':'not launched'};
}
function reportDecomposition(input){
 const entries=String(input.values??'').split(',').map(v=>v.trim());
 if(entries.length<1||entries.length>8||entries.some(v=>!/^[-]?\d+$/.test(v)))throw Error('Enter one to eight comma-separated whole numbers.');
 const values=entries.map((value)=>integer(value,'Entry',-1000,1000));
 const style=String(input.style??'').trim();
 if(!['plain','labeled'].includes(style))throw Error('Choose plain or labeled.');
 const total=values.reduce((a,b)=>a+b,0), formatted=style==='plain'?String(total):`Total: ${total}`;
 const source=['values = validate(input_values)','total = calculate_total(values)',`report = format_${style}(total)`,'display(report)'].join('\n');
 const frames=[
  frame('Validate inputs','Check each entry before calculation. Invalid inputs stop the report.',1,{values:list(values)},['Entry','Status'],values.map(x=>[x,'valid'])),
  frame('Calculate total','Add the validated values. This step is independent of display style.',2,{values:list(values),total},['Input values','Total'],[[list(values),total]]),
  frame('Format result','Choose a representation without changing the total.',3,{total,report:formatted},['Total','Report'],[[total,formatted]]),
  frame('Display report','Present the formatted result to the reader.',4,{output:formatted},['Output'],[[formatted]]),
 ];
 return {source,frames,result:total};
}
function prefixInvariant(input){
 const parts=String(input.values??'').split(',').map(v=>v.trim());
 if(!parts.length||parts.length>8||parts.some(v=>!/^[-]?\d+$/.test(v)))throw Error('Enter one to eight comma-separated whole numbers.');
 const values=parts.map(v=>integer(v,'Entry',-1000,1000));
 const next=integer(input.next,'Next position',1,values.length+1);
 const lines=[`values = [${values.join(', ')}]`,'total = 0','for value in values:','    total = total + value'];
 let total=0;
 const frames=[frame('Initialize total','Before the first iteration, the processed prefix is empty and its sum is zero.',2,{prefix:'[]',total},['Processed prefix','Total'],[['[]',total]])];
 for(let i=0;i<values.length;i++){
  const before=total;total+=values[i];
  frames.push(frame(`Process position ${i+1}`,`The prefix sum ${before} plus ${values[i]} becomes ${total}.`,4,{value:values[i],prefix:list(values.slice(0,i+1)),total},['Processed prefix','Total'],[[list(values.slice(0,i+1)),total]]));
 }
 const result=values.slice(0,next-1).reduce((a,b)=>a+b,0);
 return {source:lines.join('\n'),frames,result};
}
function cNullTerminator(input){
 const before=String(input.before??''),after=String(input.after??'');
 if(!/^[a-z]{0,6}$/.test(before)||!/^[a-z]{0,6}$/.test(after))throw Error('Use up to six lowercase letters on each side.');
 const chars=[...before,'\0',...after,'\0'];
 const initializer=chars.map(c=>c==='\0'?"'\\0'":`'${c}'`).join(', ');
 const source=`char s[${chars.length}] = {${initializer}};\nprintf("%zu %zu\\n", strlen(s), sizeof s);`;
 const frames=[frame('Allocate the array','Every initializer occupies one byte in this char array.',1,{capacity:chars.length},['Index','Byte'],chars.map((c,i)=>[i,c==='\0'?'NUL':c]))];
 for(let index=0;index<=before.length;index++){
  const stop=chars[index]==='\0';
  frames.push(frame(stop?'Stop at NUL':`Visit index ${index}`,stop?'strlen stops before the first NUL byte.':'Count this character and continue.',2,{index,byte:stop?'NUL':chars[index],length:index},['Index','Byte','Count'],[[index,stop?'NUL':chars[index],index]]));
 }
 frames.push(frame('Compare lengths','sizeof s counts all bytes of this array in the same scope, including both terminators and trailing bytes.',2,{strlen:before.length,sizeof:chars.length},['strlen','sizeof s'],[[before.length,chars.length]]));
 return {source,frames,result:[before.length,chars.length]};
}
function tcpCumulativeAck(input){
 const mode=String(input.arrival??'').trim();
 if(!['in_order','gap_first'].includes(mode))throw Error('Choose in_order or gap_first.');
 const ordered=mode==='in_order';
 const events=ordered?[[100,199]]:[[150,199],[100,149]];
 let expected=100; const received=new Set();
 const frames=[frame('Start receiving','Assume bytes before 100 arrived, the receiver expects byte 100, and out-of-order bytes are buffered.',1,{next_expected:100},['Received range','Cumulative ACK'],[['none',100]])];
 for(let n=0;n<events.length;n++){
  const [start,end]=events[n];for(let b=start;b<=end;b++)received.add(b);
  while(received.has(expected))expected++;
  frames.push(frame(`Receive bytes ${start}–${end}`,expected===100?'The gap at byte 100 remains, so the cumulative ACK stays at 100.':'The contiguous prefix is now complete through byte '+(expected-1)+'.',n+2,{received:`${start}–${end}`,next_expected:expected},['Received range','Cumulative ACK'],[[`${start}–${end}`,expected]]));
 }
 frames.push(frame('Interpret the ACK','An ACK reports the next byte expected by TCP. It does not prove application processing.',events.length+1,{next_expected:expected},['Cumulative ACK'],[[expected]]));
 const source=['next_expected = 100',...events.map(([a,b])=>`receive(${a}, ${b})  # inclusive byte range`)].join('\n');
 return {source,frames,result:ordered?200:100};
}
function directionDisplacement(input){
 const east=integer(input.east,'East distance',0,100),north=integer(input.north,'North distance',0,100),west=integer(input.west,'West distance',0,100);
 let x=0,y=0,distance=0;
 const states=[['Start',0,0,0,'Begin at the origin.'],['Walk east',east,0,east,'East increases the horizontal coordinate.'],['Walk north',east,north,east+north,'North increases the vertical coordinate.'],['Walk west',east-west,north,east+north+west,'West reduces the horizontal coordinate.']];
 const frames=states.map(([title,nx,ny,travel,detail],index)=>{
  x=nx;y=ny;distance=travel;
  return {...frame(title,detail,Math.max(1,index),{x,y,distance},['Position','Distance traveled'],[[`(${x}, ${y})`,distance]]),coordinate:{x,y}};
 });
 const source=[`walk east ${east} km`,`walk north ${north} km`,`walk west ${west} km`].join('\n');
 return {source,frames,result:[x,y]};
}
export const referenceSemantics={pythonComprehension:comprehension,pythonDefaultList:defaults,javaPassByValue,pythonNames,javaHashLookup,javaToolchain,reportDecomposition,prefixInvariant,cNullTerminator,tcpCumulativeAck,directionDisplacement};
