// Deterministic formative reasoning models for existing placement question families.
// No runtime execution, inferred answer, or publication authority.
export const PLACEMENT_FAMILIES=Object.freeze([
"successive-percent","simple-interest","percent-of-base","profit-percent","discount-amount","compound-two-years","equal-worker-time","ratio-share","missing-average","probability-count","rank-from-bottom","arithmetic-series-next","direction-net-east","letter-shift","linear-seat-order","reading-comparison","subject-verb-singular","plural-agreement","chronological-connectors","pseudo-conditional-count","pseudo-while-halving","pseudo-break-before-add","pseudo-continue-multiples","pseudo-swap-with-temp","pseudo-nested-rectangle-skip"
]);
export function modelPlacement(family,{data,n,a,push,cost}){
 const sum=x=>x.reduce((p,v)=>p+v,0);
 let answer,edge;
 switch(family){
 case "successive-percent":{
  const p=n("Original"),up=parseInt(data.Increase),down=parseInt(data.Decrease),increased=p*(100+up)/100;
  push("Calculate the increase using the original price.",{original:p,rate:up,increase:p*up/100,newPrice:increased});
  answer=increased*(100-down)/100;push("The decrease uses the increased price, not the original.",{base:increased,rate:down,decrease:increased*down/100,final:answer});edge="Equal positive rise and fall percentages do not cancel because the bases differ.";break;
 }
 case "simple-interest":{
  const p=n("Principal"),r=parseInt(data.Rate),t=n("Years"),annual=p*r/100;
  push("Compute one year's interest on the original principal.",{principal:p,rate:r,annual});
  answer=annual*t;push("Multiply by the number of years; exclude principal.",{annual,years:t,interest:answer});edge="For simple interest the principal remains the calculation base each year.";break;
 }
 case "percent-of-base":{
  const p=n("Percent"),b=n("Base");push("A percentage means parts per hundred.",{percent:p,fraction:p+"/100"});
  answer=b*p/100;push("Multiply the base by that fraction.",{base:b,product:b*p,divideBy:100,result:answer});edge="A percentage can exceed 100; a zero base gives zero.";break;
 }
 case "profit-percent":{
  const c=n("Cost"),s=n("Selling"),profit=s-c;push("Subtract cost from selling price.",{cost:c,selling:s,profit});
  answer=profit*100/c;push("Divide profit by cost and multiply by 100.",{profit,base:c,percent:answer});edge="A selling price below cost gives a loss; cost must be positive for this percentage.";break;
 }
 case "discount-amount":{
  const m=n("Marked price"),r=n("Discount %"),off=m*r/100;push("Calculate the discount on the marked price.",{marked:m,rate:r,discount:off});
  answer=m-off;push("Subtract the discount to obtain the payable price.",{marked:m,discount:off,payable:answer});edge="A 100% discount leaves zero payable before any separately specified fees.";break;
 }
 case "compound-two-years":{
  const p=n("Principal"),r=n("Annual rate");let balance=p;
  for(let y=1;y<=2;y++){const prior=balance,interest=prior*r/100;balance=prior+interest;push("Credit interest to the current balance.",{year:y,opening:prior,interest,closing:balance});}
  answer=balance;edge="The second year's interest includes interest earned in the first year; this is not simple interest.";break;
 }
 case "equal-worker-time":{
  const w=n("Worker-days"),k=n("Workers");push("The job requires the same total worker-days.",{work:w,workers:k});
  answer=w/k;push("Divide fixed work by the number of identical workers.",{workerDays:w,workers:k,days:answer});edge="This inverse relationship assumes constant independent rates; zero workers cannot complete the job.";break;
 }
 case "ratio-share":{
  const [x,y]=data.Ratio.split(":").map(Number),t=n("Total"),parts=x+y;push("Add both ratio parts.",{first:x,second:y,totalParts:parts});
  const unit=t/parts;answer=unit*x;push("Find one part, then multiply by the first ratio.",{total:t,onePart:unit,firstShare:answer,secondShare:unit*y});edge="The shares must add to the total; the first ratio number alone is not a percentage.";break;
 }
 case "missing-average":{
  const mean=n("Mean"),known=a("Known scores"),total=mean*(known.length+1);push("Recover the total from the mean and the number of scores.",{mean,count:known.length+1,total});
  const subtotal=sum(known);answer=total-subtotal;push("Subtract the sum of all known scores.",{knownSum:subtotal,total,missing:answer});edge="Use the full number of scores, including the missing one, when recovering the total.";break;
 }
 case "probability-count":{
  const red=n("Red"),blue=n("Blue"),total=red+blue;push("Count favorable and total equally likely outcomes.",{favorable:red,total,fraction:red+"/"+total});
  let x=red,y=total;while(y){const rem=x%y;push("Find the common divisor with Euclid's algorithm.",{dividend:x,divisor:y,remainder:rem});x=y;y=rem;}
  answer=(red/x)+"/"+(total/x);push("Divide numerator and denominator by their GCD.",{gcd:x,probability:answer});edge="The uniform draw assumption matters; an empty bag has no defined draw probability.";break;
 }
 case "rank-from-bottom":{
  const total=n("Total people"),rank=n("Front rank"),behind=total-rank;push("Subtract the front rank to count people strictly behind Riya.",{total,frontRank:rank,behind});
  answer=behind+1;push("Include Riya herself when counting from the back.",{behind,self:1,backRank:answer});edge="The person first from the front is last from the back; the two ranks sum to total plus one.";break;
 }
 case "arithmetic-series-next":{
  const seq=a("Sequence"),d=seq[1]-seq[0];for(let i=1;i<seq.length;i++)push("Check the difference between consecutive terms.",{previous:seq[i-1],current:seq[i],difference:seq[i]-seq[i-1]});
  answer=seq.at(-1)+d;push("Add the same stated constant difference to the final term.",{last:seq.at(-1),difference:d,next:answer});edge="Without the stated constant-difference rule a finite sequence can have several continuations.";break;
 }
 case "direction-net-east":{
  let x=0,y=0;x+=n("East");push("Move east along the horizontal axis.",{east:x,north:y});y+=n("North");push("Move north; the east coordinate stays unchanged.",{east:x,north:y});x-=n("West");answer=x;push("Subtract the westward movement from the east coordinate.",{east:x,north:y});edge="East displacement is not the total distance walked or the straight-line distance.";break;
 }
 case "letter-shift":{
  const k=n("Shift");let result="";for(const c of data.Original){const index=c.charCodeAt(0)-65,shifted=(index+k)%26,out=String.fromCharCode(65+shifted);result+=out;push("Shift this letter by the given number of alphabet positions.",{letter:c,index,shift:k,newIndex:shifted,encoded:result});}
  answer=result;edge="For a cyclic alphabet shift, positions beyond Z wrap to A; preserve character order.";break;
 }
 case "linear-seat-order":{
  const [left,middle]=data["Left relation"].split(" < "),[m2,right]=data["Right relation"].split(" < ");if(middle!==m2)throw Error("Unmatched seating relation");
  push("Place the immediately-left pair in order.",{left,middle});push("Attach the immediately-right neighbor.",{left,middle,right});answer=middle;edge="The facing direction and immediate-neighbor wording matter; a general left relation may not imply adjacency.";break;
 }
 case "reading-comparison":{
  const m=n("Monday returns"),t=n("Tuesday returns"),delta=m-t;push("Extract only the two counts explicitly supplied.",{Monday:m,Tuesday:t});push("Compare those counts by subtraction.",{Monday:m,Tuesday:t,difference:delta});
  answer="Monday had "+delta+" more returns than Tuesday.";edge="The passage does not support claims about other days or why returns changed.";break;
 }
 case "subject-verb-singular":{
  const subject=data.Subject,head=data["Head noun"];push("Find the head noun of the subject phrase.",{subject,head,number:"singular"});
  push("The plural noun in the prepositional phrase does not control agreement.",{head,modifier:"of supplies",verb:"is"});
  answer=subject+" is ready.";edge="Do not select the verb solely by the nearest noun; identify the grammatical subject.";break;
 }
 case "plural-agreement":{
  const subject=data.Subject,verb=data.Verb;push("Identify the plural subject, ignoring its location phrase.",{subject,number:"plural",modifier:"in the hall"});
  push("Use the simple-present base verb with this plural subject.",{subject,verb});answer="The "+subject+" in the hall "+verb+" quietly.";edge="A third-person singular subject usually takes an -s form; this subject is plural.";break;
 }
 case "chronological-connectors":{
  const order=["First","Next","Finally"].map(marker=>{const key=Object.keys(data).find(k=>data[k]===marker);if(!key)throw Error("Missing time marker");return key;});
  for(let i=0;i<order.length;i++)push("Place the sentence with this explicit time marker.",{marker:data[order[i]],sentence:order[i],sequence:order.slice(0,i+1).join(", ")});
  answer=order.join(", ");edge="These explicit markers fix the order; without them, use meaning and logical dependencies.";break;
 }
 case "pseudo-conditional-count":{
  let count=0;for(let j=1;j<=n("Limit");j++){const even=j%2===0,notThree=j%3!==0;if(even&&notThree)count++;push("Increment only when both conditions are true.",{j,even,notDivisibleBy3:notThree,count});}
  answer=count;cost("O(n)","O(1)","Direct loop through n positive integers.");edge="A multiple of six is even but fails the second condition.";break;
 }
 case "pseudo-while-halving":{
  let x=n("Initial"),count=0;while(x>0){const before=x;x=Math.floor(x/2);count++;push("The condition is true; halve using floor division.",{before,after:x,count});}
  answer=count;push("x is zero; exit without another increment.",{x,count});cost("O(log n) for n≥1","O(1)","Repeated integer halving of a positive input.");edge="If x starts at zero, the loop runs zero times.";break;
 }
 case "pseudo-break-before-add":{
  let total=0;for(let j=1;j<=n("Limit");j++){if(j===n("Break")){push("BREAK exits before adding this value.",{j,total,action:"exit"});break;}total+=j;push("Add this value because the break condition is false.",{j,total});}
  answer=total;cost("O(n) worst case","O(1)","Stop at the break value if reached.");edge="A break on the first iteration leaves total zero; the break value is never added.";break;
 }
 case "pseudo-continue-multiples":{
  let total=0;for(let j=1;j<=n("Limit");j++){const skip=j%3===0;if(!skip)total+=j;push(skip?"CONTINUE skips only this iteration's addition.":"Add the nonmultiple of three.",{j,remainder:j%3,action:skip?"skip":"add",total});}
  answer=total;cost("O(n)","O(1)","One loop over n values.");edge="CONTINUE is not BREAK; subsequent iterations still run.";break;
 }
 case "pseudo-swap-with-temp":{
  let x=n("Initial a"),y=n("Initial b"),temp=x;push("Save a before overwriting it.",{a:x,b:y,temp});x=y;push("Assign the old b to a.",{a:x,b:y,temp});y=temp;push("Restore the saved old a into b.",{a:x,b:y,temp});answer=2*x+y;push("Evaluate the requested expression after the swap.",{a:x,b:y,result:answer});cost("O(1)","O(1)","Three assignments and fixed arithmetic.");edge="Without a temporary or equivalent simultaneous assignment, the original a would be lost.";break;
 }
 case "pseudo-nested-rectangle-skip":{
  const outer=n("Outer"),inner=n("Inner");let count=0;
  for(let x=1;x<=outer;x++){const excluded=x<=inner?1:0,before=count;count+=inner-excluded;push("Group one inner-loop row: every y except y=x increments count.",{x,innerIterations:inner,skipped:excluded,before,added:inner-excluded,count});}
  answer=count;cost("O(mn) direct loop","O(1)","Display groups each inner row; formula mn−min(m,n) for positive bounds.");edge="When x exceeds the inner bound no y equals x, so the entire row increments.";break;
 }
 default:throw Error("Unhandled placement family "+family);
 }
 push("Edge case to remember: "+edge,{answer});
 return answer;
}
