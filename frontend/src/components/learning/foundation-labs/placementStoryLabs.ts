import type {Control,Demo,Frame} from "./contracts";
const c=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const f=(title:string,narration:string,cells:Frame["cells"],output?:string,layout:Frame["layout"]="flow"):Frame=>({title,narration,cells,output,layout});
const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const lab=(id:string,title:string,purpose:string,controls:Control[],trace:Demo["trace"],shortcut:string,trap:string):Demo=>({id,title,purpose,controls,trace,shortcut,trap});
const gcd=(a:number,b:number):number=>{while(b)[a,b]=[b,a%b];return a;};
const fraction=(a:number,b:number)=>{const g=gcd(a,b);return (a/g)+"/"+(b/g);};
export const placementStoryLabs:Demo[]=[
 lab("placement-percent","Find one percent first","Identify the base and scale the percentage.",
 [control("base","Hundreds of units",1,10,2),control("rate","Percent",0,100,15)],({base,rate})=>[
 f("Whole","The entire quantity represents 100%.",[c("Base",base*100),c("Whole","100%")]),
 f("One percent","Divide the base by 100.",[c("1% of base",base,true)]),
 f("Scale","Multiply the one-percent share by the required percent.",[c("Shares",rate),c("Value",base*rate,true)],String(base*rate))
 ],"Part = base × percent / 100.","The rate is not the denominator."),
 lab("placement-profit","Profit on cost","Keep the cost base distinct from the selling price.",
 [control("selling","Selling price",100,400,250)],({selling})=>{
 const cost=200,profit=selling-cost,rate=profit/2;
 return [f("Compare prices","Cost is the reference quantity.",[c("Cost",cost),c("Selling",selling)]),f("Difference",profit<0?"Negative profit represents loss.":"Subtract cost from selling price.",[c("Profit",profit,true)]),f("Rate","Divide by cost and multiply by 100.",[c("Cost",cost),c("Signed profit %",rate,true)],rate+"%")];
 },"Profit % = 100 × (selling − cost) / cost.","Dividing by selling price changes the meaning."),
 lab("placement-compound","The balance changes","Use an updated balance each year.",
 [control("rate","Annual rate (%)",0,30,10),control("principal","Thousands of units",1,5,1)],({rate,principal})=>{
 const p=principal*1000,first=p*(100+rate)/100,second=first*(100+rate)/100;
 return [f("Principal","Begin at year zero.",[c("Balance",p)]),f("Year one","Earn interest on the initial principal.",[c("Interest",p*rate/100),c("Balance",first,true)],undefined,"timeline"),f("Year two","Earn interest on the updated balance.",[c("Base",first),c("Interest",first*rate/100),c("Balance",second,true)],String(second),"timeline")];
 },"Multiply by (100 + rate)/100 each year.","Do not keep the second year's base fixed."),
 lab("placement-workers","Work rate","Compare identical workers completing a fixed job.",
 [control("workers","Identical workers",1,6,3)],({workers})=>[
 f("Fixed work","One worker needs 12 days.",[c("Worker-days",12)]),
 f("Team rate","The team completes one worker-day of work per worker each day.",[c("Workers",workers),c("Worker-days/day",workers,true)]),
 f("Completion","Divide total work by the team rate.",[c("Days",12/workers,true)],String(12/workers))
 ],"Time = work / rate.","More identical workers reduce time under these assumptions."),
 lab("placement-relative-speed","Closing the gap","Track opposing movements in the same time period.",
 [control("distance","Distance (multiples of 60 km)",1,5,2)],({distance})=>{
 const km=distance*60,frames=[f("Start","Two cyclists start at opposite ends.",[c("Separation",km),c("Speed A",20),c("Speed B",40)],undefined,"relation")];
 for(let t=1;t<=distance;t++)frames.push(f("Hour "+t,"Both cyclists reduce the gap.",[c("A position",20*t),c("B position",km-40*t),c("Gap",km-60*t,true)],t===distance?t+" hours":undefined,"relation"));
 return frames;
 },"Meeting time = distance / sum of opposing speeds.","Do not subtract these speeds."),
 lab("placement-probability","All possible outcomes","Compare the favorable count with the entire bag.",
 [control("red","Red balls",1,9,3),control("blue","Blue balls",0,12,9)],({red,blue})=>[
 f("Bag","Every individual ball has the same chance.",[c("Red",red),c("Blue",blue)],undefined,"relation"),
 f("Count","Both colors belong in the denominator.",[c("Favorable",red),c("Total",red+blue,true)]),
 f("Probability","Reduce the fraction to lowest terms.",[c("Probability",fraction(red,red+blue),true)],fraction(red,red+blue))
 ],"Favorable / total.","The denominator includes favorable outcomes."),
 lab("placement-gcd","Remainders reveal the divisor","Follow Euclid's algorithm until the remainder is zero.",
 [control("a","First length",1,36,18),control("b","Second length",1,36,24)],({a,b})=>{
 const frames=[f("Lengths","Look for a divisor shared by both lengths.",[c("a",a),c("b",b)])];let x=a,y=b;
 while(y){const rem=x%y;frames.push(f("Divide","Replace the pair by divisor and remainder.",[c("Dividend",x),c("Divisor",y),c("Remainder",rem,true)]));[x,y]=[y,rem];}
 return [...frames,f("Done","The last nonzero divisor is the GCD.",[c("GCD",x,true)],String(x))];
 },"gcd(a,b) = gcd(b,a mod b).","GCD is a divisor, not the least common multiple."),
 lab("placement-series","Measure the gap","Continue a sequence under a specified constant-difference rule.",
 [control("start","First term",0,12,4),control("diff","Constant difference",-4,8,3)],({start,diff})=>{
 const a=Array.from({length:4},(_,i)=>start+i*diff);
 return [f("Sequence","Look at the four known terms.",a.map((v,i)=>c("Term "+(i+1),v)),undefined,"array"),f("Gap","Each adjacent gap is the same.",[c("Difference",diff,true)]),f("Next","Add one more difference.",[...a.map((v,i)=>c("Term "+(i+1),v)),c("Term 5",start+4*diff,true)],String(start+4*diff),"array")];
 },"First term + number of gaps × difference.","The fifth term has four gaps from the first."),
 lab("placement-direction","Net position","Track east-west and north-south independently.",
 [control("east","East (m)",0,12,8),control("north","North (m)",0,10,3),control("west","West (m)",0,12,5)],({east,north,west})=>[
 f("Origin","Start at (0,0).",[c("x",0),c("y",0)],undefined,"relation"),
 f("East","Increase x only.",[c("x",east,true),c("y",0)],undefined,"relation"),
 f("North","Increase y only.",[c("x",east),c("y",north,true)],undefined,"relation"),
 f("West","Subtract westward movement from x.",[c("x",east-west,true),c("y",north)],(east-west)+" m","relation")
 ],"Use signed displacement for each axis.","Negative x means west of origin, not negative distance."),
 lab("placement-agreement","Find the subject head","Choose the verb for singular or plural subjects.",
 [control("plural","Head noun (0=box, 1=boxes)",0,1,0)],({plural})=>{
 const noun=plural?"boxes":"box",verb=plural?"are":"is";
 return [f("Read","The sentence contains a modifying of-phrase.",[c("Subject","The "+noun+" of pens")],undefined,"passage"),f("Find head","The head noun controls agreement.",[c("Head",noun,true),c("Modifier","of pens")],undefined,"passage"),f("Choose","Match the verb to the number of the head noun.",[c("Sentence","The "+noun+" of pens "+verb+" ready.",true)],verb,"passage")];
 },"Find the head noun before the verb.","The nearest noun is not necessarily the subject.")
];
export const placementStoryBindings:Readonly<Record<string,string>>={
 "aptitude.percentage.fundamentals.01":"placement-percent",
 "aptitude.profit_loss.01":"placement-profit",
 "aptitude.compound_interest.01":"placement-compound",
 "aptitude.combined_work.01":"placement-workers",
 "aptitude.relative_speed.01":"placement-relative-speed",
 "aptitude.probability.01":"placement-probability",
 "aptitude.hcf_lcm.01":"placement-gcd",
 "reasoning.number_series.01":"placement-series",
 "reasoning.direction_sense.01":"placement-direction",
 "verbal.sentence_correction.01":"placement-agreement"
};
