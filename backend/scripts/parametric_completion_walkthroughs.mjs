// Authored reasoning models, never runtime or review evidence.
export const COMPLETION_FAMILIES=Object.freeze(["quant-mixture-target-volume","quant-two-year-compound-unequal-rates","quant-three-club-union","quant-two-red-without-replacement","pseudo-reverse-digits","pseudo-sentinel-stop-sum","pseudo-prefix-running-total","pseudo-binary-shift-count","pseudo-euclid-remainder-iterations","pseudo-mirror-comparison-count","pseudo-grid-alternating-cells"]);
export function modelCompletion(family,{data,n,a,push,cost}){
 let answer,edge;
 const gcd=(x,y)=>y?gcd(y,x%y):x;
 switch(family){
 case "quant-mixture-target-volume":{
 const l=n("Cheap ₹/L"),h=n("Expensive ₹/L"),t=n("Target ₹/L"),v=n("Total L");
 push("Find the extra cost per litre required above the cheaper price.",{target:t,cheaper:l,premium:t-l});
 push("Compute the total extra cost and the difference between the two prices.",{extra:v*(t-l),difference:h-l});
 answer=v*(t-l)/(h-l);push("Divide the extra cost by the difference in prices.",{"high-cost litres":answer,"low-cost litres":v-answer});
 edge="The target must be between the two component prices.";break;}
 case "quant-two-year-compound-unequal-rates":{
 const p=n("Principal"),r=n("Year 1 %"),s=n("Year 2 %"),i1=p*r/100,b1=p+i1,i2=b1*s/100;
 push("Calculate year-one interest on the original principal.",{principal:p,rate:r,interest:i1,balance:b1});
 push("Calculate year-two interest on the new balance.",{principal:b1,rate:s,interest:i2,balance:b1+i2});
 answer=i1+i2;push("Add both interest amounts; exclude the original principal.",{i1,i2,interest:answer});
 edge="Do not apply both rates to the original principal.";break;}
 case "quant-three-club-union":{
 const A=n("Art"),B=n("Books"),C=n("Coding"),AB=n("Art∩Books"),AC=n("Art∩Coding"),BC=n("Books∩Coding"),ABC=n("All three");
 let total=A+B+C;push("Add memberships, including duplicate memberships.",{A,B,C,total});
 total-=AB+AC+BC;push("Subtract each pairwise overlap.",{AB,AC,BC,total});
 answer=total+ABC;push("Restore the triple overlap once.",{ABC,union:answer});edge="Pairwise overlaps include the triple intersection.";break;}
 case "quant-two-red-without-replacement":{
 const r=n("Red"),b=n("Blue"),t=r+b;
 push("The first draw has red choices out of all balls.",{red:r,total:t,probability:r+"/"+t});
 push("After a red draw, remove one red ball.",{red:r-1,blue:b,total:t-1,probability:(r-1)+"/"+(t-1)});
 const num=r*(r-1),den=t*(t-1),g=gcd(num,den);answer=num/g+"/"+den/g;
 push("Multiply conditional probabilities and reduce.",{numerator:num,denominator:den,gcd:g,fraction:answer});edge="With replacement, the second probability would be unchanged.";break;}
 case "pseudo-reverse-digits":{
 let v=n("Input"),rev=0;while(v>0){const digit=v%10,before=rev,old=v;rev=rev*10+digit;v=Math.floor(v/10);push("Extract the units digit, append it to rev, then remove it from n.",{"old n":old,digit,"old rev":before,rev,"new n":v});}
 answer=rev;cost("O(d)","O(1)","d decimal digits; bounded integer arithmetic.");edge="Integer reversal drops leading zeros in the result.";break;}
 case "pseudo-sentinel-stop-sum":{
 let sum=0;for(const [index,x] of a("Values").entries()){if(x===n("Sentinel")){push("The sentinel matches. Break before adding it.",{index,x,sum});break;}const before=sum;sum+=x;push("Add the non-sentinel value.",{index,x,before,sum});}
 answer=sum;cost("O(k)","O(1)","k inspected values, including a sentinel if encountered.");edge="If the first value is the sentinel, the sum remains zero.";break;}
 case "pseudo-prefix-running-total":{
 const arr=a("Array"),target=n("Index"),prefix=[];let total=0;
 for(let j=0;j<arr.length;j++){const before=total;total+=arr[j];prefix.push(total);push("Add a[j], then save the inclusive prefix.",{index:j,value:arr[j],before,total,prefix:prefix.join(", ")});}
 answer=prefix[target];push("Read the requested prefix entry.",{index:target,value:answer});cost("O(n)","O(n)","Materialized prefix array.");edge="An inclusive prefix includes the current index.";break;}
 case "pseudo-binary-shift-count":{
 let x=n("Start"),count=0;while(x>0){const old=x;x=Math.floor(x/2);count++;push("Floor-divide by two and count the iteration.",{before:old,after:x,count});}
 answer=count;cost("O(log n)","O(1)","Positive n; bounded integer arithmetic.");edge="An initial zero executes no iterations.";break;}
 case "pseudo-euclid-remainder-iterations":{
 let x=n("Initial a"),y=n("Initial b"),steps=0;while(y!==0){const r=x%y;push("Compute the remainder and shift the pair.",{a:x,b:y,remainder:r,"new a":y,"new b":r,steps:++steps});x=y;y=r;}
 answer=steps;push("b is zero. Read the step count, not the GCD.",{gcd:x,steps});cost("O(log min(a,b))","O(1)","Positive integers; unit-cost arithmetic.");edge="Count the iteration producing zero remainder.";break;}
 case "pseudo-mirror-comparison-count":{
 const arr=a("Array");let l=0,r=arr.length-1,count=0;
 while(l<r){const x=arr[l],y=arr[r],match=x===y;push(match?"Count this matching pair and move inward.":"Stop at the mismatch without counting it.",{left:l,right:r,"left value":x,"right value":y,matches:count+Number(match)});if(!match)break;count++;l++;r--;}
 answer=count;cost("O(n)","O(1)","At most floor(n/2) mirrored comparisons.");edge="The middle element is not compared with itself.";break;}
 case "pseudo-grid-alternating-cells":{
 const rows=n("Rows"),cols=n("Columns");let total=0;
 for(let r=0;r<rows;r++){const accepted=[];for(let c=0;c<cols;c++)if((r+c)%2===0)accepted.push(c);total+=accepted.length;push("Count even row-plus-column sums in this row.",{row:r,columns:accepted.join(", ")||"none","row count":accepted.length,total});}
 answer=total;cost("O(R × C)","O(1)","Original nested loops, excluding teaching snapshots.");edge="An odd-sized grid has one extra square of the starting color.";break;}
 default:throw Error("Unsupported completion family "+family);
 }
 push("Edge case to remember: "+edge,{answer});return answer;
}
