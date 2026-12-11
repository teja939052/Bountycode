import type {Control,Demo,Frame} from "./contracts";
type Values=Record<string,number>;
type Result=number|string;
type Stage=[string,Result];
type Spec={n:number;controls:Control[];rule:string;trap:string;solve:(v:Values)=>[Stage[],Result]};
const c=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const show=(v:Result)=>typeof v==="number"?String(Number(v.toFixed(6))):v;
const cell=(label:string,value:Result,active=false)=>({label,value:show(value),active});
const gcd=(a:number,b:number):number=>b?gcd(b,a%b):a;
const fraction=(a:number,b:number)=>{const g=gcd(Math.abs(a),b);return (a/g)+"/"+(b/g)};
const fact=(n:number)=>{let p=1;for(let i=2;i<=n;i++)p*=i;return p};
const choose=(n:number,r:number)=>r<0||r>n?0:fact(n)/(fact(r)*fact(n-r));
const mod=(x:number,m:number)=>((x%m)+m)%m;
const specs:Spec[]=[
{n:95,controls:[c("a","First integer",-20,20,3),c("b","Subtract integer",-20,20,8),c("m","Positive modulus",2,12,7)],rule:"Normalize the signed difference modulo m.",trap:"A language remainder can be negative; the mathematical remainder is nonnegative.",solve:({a,b,m})=>[[["Signed difference",a-b],["Raw remainder",(a-b)%m]],mod(a-b,m)]},
{n:96,controls:[c("a","Bit 3",0,1,1),c("b","Bit 2",0,1,0),c("d","Bit 1",0,1,1),c("e","Bit 0",0,1,1)],rule:"Multiply each bit by its power of two, then add.",trap:"Binary place weights are powers of two, not ten.",solve:({a,b,d,e})=>[[["Bit 3 × 8",a*8],["Bit 2 × 4",b*4],["Bit 1 × 2",d*2],["Bit 0 × 1",e]],8*a+4*b+2*d+e]},
{n:97,controls:[c("digit","Digit",0,9,6),c("position","Position from right (units=0)",0,5,3)],rule:"Face value is the digit; place value is digit times 10 to its position.",trap:"A zero digit contributes zero at any position.",solve:({digit,position})=>[[["Face value",digit],["Place weight",10**position]],digit*10**position]},
{n:98,controls:[c("a","Thousands digit",1,9,2),c("b","Hundreds digit",0,9,7),c("d","Tens digit",0,9,3),c("e","Units digit",0,9,9)],rule:"A number is divisible by 11 when its alternating digit sum is divisible by 11.",trap:"The alternating sum may be zero or a negative multiple of 11.",solve:({a,b,d,e})=>[[["Positive positions",a+d],["Negative positions",b+e],["Difference",a+d-b-e]],(a+d-b-e)%11===0?"yes":"no"]},
{n:99,controls:[c("n","Inclusive upper bound",0,100,46),c("d","Positive divisor",1,15,7)],rule:"Floor N/d, then multiply by d.",trap:"Rounding to the nearest quotient may exceed the bound.",solve:({n,d})=>[[["Quotient floor",Math.floor(n/d)]],d*Math.floor(n/d)]},
{n:100,controls:[c("a","Available exponent of 2",0,8,2),c("k","Required exponent of 2",0,8,5)],rule:"For divisibility by 2^k, the product needs exponent at least k.",trap:"An unrelated odd factor cannot supply missing factors of two.",solve:({a,k})=>[[["Current power",2**a],["Required power",2**k],["Missing exponent",Math.max(0,k-a)]],2**Math.max(0,k-a)]},
{n:101,controls:[c("g","Common GCD",1,8,3),c("a","First reduced factor",1,8,2),c("b","Second reduced factor",1,8,5)],rule:"Use gcd × lcm = first number × second number; compute valid given values.",trap:"Arbitrary GCD and LCM inputs need not form a valid pair.",solve:({g,a,b})=>{const x=g*a,y=g*b,h=gcd(x,y),l=x*y/h;return [[["Given first number",x],["Given GCD",h],["Given LCM",l],["GCD × LCM",h*l]],h*l/x]}},
{n:102,controls:[c("a","First numerator",0,12,3),c("b","First denominator",1,12,7),c("d","Second numerator",0,12,5),c("e","Second denominator",1,12,9)],rule:"Positive denominators permit comparison through cross products.",trap:"Comparing numerators alone ignores different piece sizes.",solve:({a,b,d,e})=>[[["Left cross product",a*e],["Right cross product",d*b]],a*e===d*b?"equal":a*e>d*b?"first":"second"]},
{n:103,controls:[c("a","First numerator",0,12,2),c("b","First denominator",1,12,3),c("d","Second numerator",0,12,1),c("e","Second denominator",1,12,4)],rule:"Express both fractions using a common denominator and add.",trap:"Do not add the denominators.",solve:({a,b,d,e})=>[[["Common denominator",b*e],["Equivalent first numerator",a*e],["Equivalent second numerator",d*b],["Combined numerator",a*e+d*b]],fraction(a*e+d*b,b*e)]},
{n:104,controls:[c("block","Two-digit repeating block",0,99,27)],rule:"100x−x cancels the repeating tail; 99x equals the repeated block.",trap:"Leading zero in a two-digit block still requires multiplication by 100.",solve:({block})=>[[["Repeating decimal","0."+String(block).padStart(2,"0")+"…"],["99x",block]],fraction(block,99)]},
{n:105,controls:[c("part","Part",0,100,24),c("whole","Positive base",1,100,60)],rule:"Divide the part by the stated base, then multiply by 100.",trap:"A part greater than its base can represent more than 100%.",solve:({part,whole})=>[[["Fraction",part/whole]],100*part/whole]},
{n:106,controls:[c("old","Original amount",1,100,40),c("next","New amount",0,150,50)],rule:"Percentage change divides the signed difference by the original amount.",trap:"Dividing by the final value changes the base.",solve:({old,next})=>[[["Difference",next-old],["Original base",old]],100*(next-old)/old]},
{n:107,controls:[c("first","First change percent",-50,80,20),c("total","Overall change percent",-50,100,8)],rule:"Divide the overall multiplier by the first multiplier.",trap:"Subtracting percentages ignores the changed base.",solve:({first,total})=>[[["First factor",1+first/100],["Overall factor",1+total/100],["Second factor",(1+total/100)/(1+first/100)]],100*((1+total/100)/(1+first/100)-1)]},
{n:108,controls:[c("cost","Purchase cost",1,100,50),c("extra","Additional cost",0,40,10),c("sale","Revenue",0,160,75)],rule:"Subtract all costs and divide profit by the full cost.",trap:"Ignoring an additional cost overstates profit.",solve:({cost,extra,sale})=>[[["Total cost",cost+extra],["Net profit",sale-cost-extra]],100*(sale-cost-extra)/(cost+extra)]},
{n:109,controls:[c("sale","Equal selling price per item",10,100,60),c("gain","First gain percent",0,50,20),c("loss","Second loss percent",0,50,20)],rule:"Recover each cost from its own price factor, then combine costs and revenue.",trap:"Equal selling prices do not imply equal original costs.",solve:({sale,gain,loss})=>{const a=sale/(1+gain/100),b=sale/(1-loss/100);return [[["First cost",a],["Second cost",b],["Combined profit",2*sale-a-b]],100*(2*sale-a-b)/(a+b)]}},
{n:110,controls:[c("price","Marked price",1,100,80),c("discount","Discount percent",0,50,20),c("tax","Tax percent",0,30,10)],rule:"Apply the discount before calculating tax on the discounted price.",trap:"Do not compute tax on the undiscounted base.",solve:({price,discount,tax})=>{const net=price*(1-discount/100);return [[["Discounted price",net],["Tax amount",net*tax/100]],net*(1+tax/100)]}},
{n:111,controls:[c("p","Principal",100,1000,500),c("r","Annual simple interest percent",1,20,12),c("months","Months",1,24,9)],rule:"Convert months to years before using an annual rate.",trap:"Using months as years multiplies interest by twelve.",solve:({p,r,months})=>[[["Time in years",months/12],["Annual interest",p*r/100]],p*r*months/1200]},
{n:112,controls:[c("p","Principal",100,1000,500),c("r","Nominal annual percent",0,20,10),c("years","Years",1,5,2)],rule:"Half-year compounding uses half the nominal annual rate for twice as many periods.",trap:"Do not apply the full annual rate every half year.",solve:({p,r,years})=>[[["Half-year rate",r/2],["Periods",2*years],["Growth factor",(1+r/200)**(2*years)]],p*(1+r/200)**(2*years)]},
{n:113,controls:[c("p","Initial population",100,1000,500),c("r","Annual growth percent",0,20,10),c("years","Years",1,5,3)],rule:"Each year's population becomes the next year's base.",trap:"Constant percentage growth does not add a constant number each year.",solve:({p,r,years})=>[Array.from({length:years},(_,i)=>["Year "+(i+1),p*(1+r/100)**(i+1)] as Stage),p*(1+r/100)**years]},
{n:114,controls:[c("quantity","Original ingredient units",1,100,60),c("old","Original servings",1,12,4),c("next","New servings",1,24,6)],rule:"Keep the ingredient amount per serving constant.",trap:"Additive scaling does not generally preserve the recipe ratio.",solve:({quantity,old,next})=>[[["Amount per serving",quantity/old],["Scale factor",next/old]],quantity*next/old]},
{n:115,controls:[c("b","Smaller ratio term",1,8,2),c("gap","Difference of ratio terms",1,8,3),c("difference","Difference of actual shares",1,80,30)],rule:"One ratio unit equals actual difference divided by the ratio-term difference.",trap:"Dividing by the sum of terms applies to a total, not a difference.",solve:({b,gap,difference})=>[[["Larger ratio term",b+gap],["One unit",difference/gap],["Smaller share",b*difference/gap]],(b+gap)*difference/gap]},
{n:116,controls:[c("a","First value",0,20,5),c("b","Second value",0,20,15),c("x","Frequency A",1,10,3),c("y","Frequency B",1,10,7)],rule:"Sum the value-frequency products and divide by the sum of frequencies.",trap:"The simple mean of the two values ignores unequal frequencies.",solve:({a,b,x,y})=>[[["First total",a*x],["Second total",b*y],["Frequency sum",x+y]],(a*x+b*y)/(x+y)]},
{n:117,controls:[c("a","First value",0,20,2),c("b","Second value",0,20,8),c("d","Third value",0,20,3),c("e","Fourth value",0,20,11)],rule:"Sort four values and average the two middle observations.",trap:"The mean of all values is not necessarily the median.",solve:({a,b,d,e})=>{const s=[a,b,d,e].sort((x,y)=>x-y);return [[["Sorted values",s.join(",")],["Middle pair",s[1]+","+s[2]]],(s[1]+s[2])/2]}},
{n:118,controls:[c("l","Lower concentration",0,20,10),c("gap","Concentration gap",2,20,10),c("offset","Target position percent of gap",1,99,40)],rule:"Low:high volume ratio is high−target : target−low.",trap:"Using target−low as the low-mixture amount reverses the ratio.",solve:({l,gap,offset})=>{const h=l+gap,t=l+gap*offset/100;return [[["High concentration",h],["Target",t],["Low-side weight",h-t],["High-side weight",t-l]],fraction(100-offset,offset)]}},
{n:119,controls:[c("volume","Initial volume",20,100,60),c("pct","Initial solute percent",1,20,10),c("evap","Percent of total evaporated",0,50,25)],rule:"Solute stays constant while pure solvent evaporation reduces total volume.",trap:"Solute amount does not decrease with evaporated pure solvent.",solve:({volume,pct,evap})=>{const solute=volume*pct/100,remaining=volume*(1-evap/100);return [[["Solute amount",solute],["Remaining volume",remaining]],100*solute/remaining]}},
{n:120,controls:[c("a","A completion days",1,20,6),c("b","B completion days",1,20,9)],rule:"Efficiency for a fixed job is reciprocal of completion time.",trap:"A worker taking more days has lower efficiency.",solve:({a,b})=>[[["A rate",1/a],["B rate",1/b]],fraction(b,a)]},
{n:121,controls:[c("job","Total work units",50,100,80),c("a","A units/day",1,5,4),c("b","B units/day",1,5,3),c("days","Days together",1,5,4)],rule:"Completed work is combined daily rate times elapsed days.",trap:"Add rates, not completion times.",solve:({job,a,b,days})=>[[["Joint rate",a+b],["Completed work",(a+b)*days]],job-(a+b)*days]},
{n:122,controls:[c("a","First worker units/day",1,8,4),c("b","Helper units/day",1,8,3),c("solo","Solo days",0,5,2),c("together","Joint days",0,5,3)],rule:"Calculate completed work separately before and after the helper joins.",trap:"The helper contributes nothing during the solo segment.",solve:({a,b,solo,together})=>[[["Solo work",a*solo],["Joint work",(a+b)*together]],a*solo+(a+b)*together]},
{n:123,controls:[c("a","First inlet hours to fill",1,20,6),c("b","Second inlet hours to fill",1,20,12)],rule:"Add filling rates measured in tanks per hour and invert.",trap:"Average fill times do not give joint fill time.",solve:({a,b})=>[[["Inlet A rate",1/a],["Inlet B rate",1/b],["Joint rate",1/a+1/b]],1/(1/a+1/b)]},
{n:124,controls:[c("a","First speed km/h",1,100,40),c("b","Second speed km/h",1,100,60),c("t","Hours per leg",1,5,2)],rule:"Equal time at two speeds gives their arithmetic mean.",trap:"This arithmetic mean does not apply to equal-distance legs.",solve:({a,b,t})=>[[["Total distance",(a+b)*t],["Total time",2*t]],(a+b)/2]},
{n:125,controls:[c("speed","Speed",0,180,72),c("reverse","m/s to km/h (1=yes)",0,1,0)],rule:"Multiply km/h by 5/18 for m/s; reverse by multiplying by 18/5.",trap:"Use the conversion factor in the correct direction.",solve:({speed,reverse})=>[[["Conversion factor",reverse?18/5:5/18]],speed*(reverse?18/5:5/18)]},
{n:126,controls:[c("a","Train A length m",20,200,120),c("b","Train B length m",20,200,80),c("u","A speed m/s",1,30,12),c("v","B speed m/s",1,30,8)],rule:"Opposite-direction relative speed is the sum; clearing distance is both lengths.",trap:"Clearing the other train requires more than a single train length.",solve:({a,b,u,v})=>[[["Clearance distance",a+b],["Closing speed",u+v]],(a+b)/(u+v)]},
{n:127,controls:[c("a","Fast train length m",20,200,100),c("b","Slow train length m",20,200,80),c("slow","Slow speed m/s",1,20,10),c("delta","Extra fast speed m/s",1,20,5)],rule:"For same-direction overtaking, divide both lengths by the speed difference.",trap:"Adding same-direction speeds gives the wrong relative speed.",solve:({a,b,slow,delta})=>[[["Fast speed",slow+delta],["Relative speed",delta],["Clearance distance",a+b]],(a+b)/delta]},
{n:128,controls:[c("d","One-way distance km",1,50,24),c("v","Current km/h",1,8,2),c("delta","Boat speed above current",1,15,6)],rule:"Add travel times computed separately with downstream and upstream speeds.",trap:"The round trip does not run at the still-water speed on both legs.",solve:({d,v,delta})=>[[["Downstream speed",delta+2*v],["Upstream speed",delta],["Downstream time",d/(delta+2*v)],["Upstream time",d/delta]],d/(delta+2*v)+d/delta]},
{n:129,controls:[c("a","Younger age",10,50,20),c("gap","Age difference",0,40,8),c("years","Years ago",0,10,5)],rule:"Subtract equal elapsed years from both ages; their difference is invariant.",trap:"Age ratios change even when age differences do not.",solve:({a,gap,years})=>[[["Earlier younger age",a-years],["Earlier older age",a+gap-years]],gap]},
{n:130,controls:[c("a","Nonzero multiplier",1,12,3),c("b","Constant inside brackets",-10,10,4),c("rhs","Right side",-50,50,21)],rule:"Solve a(x+b)=rhs by dividing both sides, then subtracting b.",trap:"Do not subtract the bracket constant before dividing the whole right side.",solve:({a,b,rhs})=>[[["Equation",a+"(x+"+b+")="+rhs],["x+b",rhs/a]],rhs/a-b]},
{n:131,controls:[c("a","Quadratic coefficient",1,8,1),c("b","Linear coefficient",-12,12,4),c("d","Constant",-12,12,4)],rule:"The sign of b²−4ac determines the count of distinct real roots.",trap:"Discriminant zero gives one distinct real root, not two distinct roots.",solve:({a,b,d})=>{const delta=b*b-4*a*d;return [[["b²",b*b],["4ac",4*a*d],["Discriminant",delta]],delta>0?2:delta===0?1:0]}},
{n:132,controls:[c("n","Earlier term index",1,6,2),c("gap","Index gap",1,8,3),c("x","Earlier term",-20,20,5),c("y","Later term",-20,30,17)],rule:"Divide the difference in terms by the difference in indices.",trap:"Do not divide by the later index alone.",solve:({n,gap,x,y})=>[[["Later index",n+gap],["Term difference",y-x],["Index difference",gap]],(y-x)/gap]},
{n:133,controls:[c("a","First term",1,5,2),c("r","Integer ratio",0,4,2),c("n","Term count",1,7,4)],rule:"Use a(r^n−1)/(r−1) when r≠1; otherwise sum n copies of a.",trap:"The geometric-series formula has a zero denominator at r=1.",solve:({a,r,n})=>[Array.from({length:n},(_,i)=>["Term "+(i+1),a*r**i] as Stage),r===1?a*n:a*(r**n-1)/(r-1)]},
{n:134,controls:[c("a","First-stage choices",1,8,3),c("b","Second-stage choices",1,8,4),c("d","Third-stage choices",1,8,2)],rule:"Multiply independent fixed numbers of choices across stages.",trap:"Adding stage counts does not count complete combinations.",solve:({a,b,d})=>[[["First two stages",a*b],["Third choices per pair",d]],a*b*d]},
{n:135,controls:[c("n","Distinct items",3,12,7)],rule:"Count ordered triples then divide by 3! to remove order.",trap:"A triple selected in different orders is still the same unordered triple.",solve:({n})=>[[["Ordered triples",n*(n-1)*(n-2)],["Orders per triple",6]],choose(n,3)]},
{n:136,controls:[c("n","Distinct items including pair",2,9,5)],rule:"Treat the specified adjacent pair as one block with two internal orders.",trap:"Do not count only one internal arrangement of the pair.",solve:({n})=>[[["Blocks",n-1],["Block arrangements",fact(n-1)],["Internal orders",2]],2*fact(n-1)]},
{n:137,controls:[c("n","Number of trials",1,30,20),c("p","Success probability percent",0,100,25)],rule:"Expected success count is n times the common success probability.",trap:"An expected count can be fractional; it is not a guaranteed outcome.",solve:({n,p})=>[[["Success probability",p/100]],n*p/100]},
{n:138,controls:[c("b","Outcomes satisfying B",1,20,8),c("percent","Requested A∩B share of B percent",0,100,50)],rule:"Restrict the sample space to B and count its outcomes also in A.",trap:"The denominator is B, not all original outcomes.",solve:({b,percent})=>{const both=Math.floor(b*percent/100);return [[["Actual intersection count",both],["Conditioned sample size",b]],fraction(both,b)]}},
{n:139,controls:[c("onlyA","A-only outcomes",0,20,4),c("onlyB","B-only outcomes",0,20,5),c("both","Intersection outcomes",0,20,3),c("neither","Neither outcomes",1,20,8)],rule:"Add event counts and subtract the shared outcomes once.",trap:"Adding both event probabilities counts the intersection twice.",solve:({onlyA,onlyB,both,neither})=>{const total=onlyA+onlyB+both+neither;return [[["A count",onlyA+both],["B count",onlyB+both],["Overlap",both],["Total outcomes",total]],fraction(onlyA+onlyB+both,total)]}},
{n:140,controls:[c("a","A probability percent",0,100,40),c("b","B probability percent",0,100,50)],rule:"For independent events, multiply their probabilities.",trap:"The multiplication assumes independence; it is not universal.",solve:({a,b})=>[[["A probability",a/100],["B probability",b/100]],a*b/10000]},
{n:141,controls:[c("r","Radius",1,20,7),c("pi","π approximation (0=3.14, 1=22/7)",0,1,1)],rule:"Circumference equals 2πr, using the stated approximation.",trap:"πr² is area, not circumference.",solve:({r,pi})=>[[["Chosen pi",pi?22/7:3.14],["Diameter",2*r]],2*r*(pi?22/7:3.14)]},
{n:142,controls:[c("r","Radius",1,20,10),c("angle","Central angle degrees",0,360,90)],rule:"Sector area is angle/360 times πr²; use π=3.14 in this lab.",trap:"Arc length uses circumference, not disk area.",solve:({r,angle})=>[[["Whole disk area",3.14*r*r],["Sector fraction",angle/360]],3.14*r*r*angle/360]},
{n:143,controls:[c("r","Radius",1,20,7),c("h","Height",1,20,10),c("pi","π approximation (0=3.14, 1=22/7)",0,1,1)],rule:"Multiply circular base area by perpendicular height.",trap:"Circumference times height measures curved surface area, not volume.",solve:({r,h,pi})=>[[["Base area",(pi?22/7:3.14)*r*r],["Height",h]],(pi?22/7:3.14)*r*r*h]},
{n:144,controls:[c("l","Length",1,20,5),c("w","Width",1,20,4),c("h","Height",1,20,3)],rule:"A cuboid has two faces for each product lw, lh and wh.",trap:"Volume lwh is not total surface area.",solve:({l,w,h})=>[[["Top/bottom",2*l*w],["Front/back",2*l*h],["Sides",2*w*h]],2*(l*w+l*h+w*h)]},
{n:145,controls:[c("area","Original area",1,100,12),c("k","Length scale factor",1,8,3)],rule:"Similar figures scale area by the square of the length factor.",trap:"Area does not scale by k alone.",solve:({area,k})=>[[["Length multiplier",k],["Area multiplier",k*k]],area*k*k]},
{n:146,controls:[c("a","Category A first period",0,30,12),c("b","A second period",0,30,14),c("d","Category B first period",0,30,8),c("e","B second period",0,30,10)],rule:"Aggregate comparable observations for each category before subtracting.",trap:"Do not compare a two-period total with a single-period observation.",solve:({a,b,d,e})=>[[["A total",a+b],["B total",d+e]],a+b-d-e]},
{n:147,controls:[c("a","Known category A",0,30,12),c("b","Known category B",0,30,8),c("total","Overall total",60,100,70)],rule:"For disjoint exhaustive categories, subtract known categories from total.",trap:"This calculation assumes categories neither overlap nor omit other amounts.",solve:({a,b,total})=>[[["Known subtotal",a+b]],total-a-b]},
{n:148,controls:[c("a","First transaction unit price",1,30,8),c("b","Second transaction unit price",1,30,15),c("x","First quantity",1,10,5),c("y","Second quantity",1,10,2)],rule:"Weighted unit price equals total revenue divided by total quantity.",trap:"A simple mean gives equal weight to transactions, not units.",solve:({a,b,x,y})=>[[["First revenue",a*x],["Second revenue",b*y],["Total quantity",x+y]],(a*x+b*y)/(x+y)]},
{n:149,controls:[c("part","Selected category count",0,30,12),c("other","Other category count",1,30,18)],rule:"Central angle equals the category fraction of total times 360 degrees.",trap:"Use the full total including the selected category.",solve:({part,other})=>[[["Total",part+other],["Category fraction",part/(part+other)]],360*part/(part+other)]},
{n:150,controls:[c("old","Earlier period total",1,100,40),c("next","Later period total",0,150,50)],rule:"Growth rate divides the period difference by the earlier total.",trap:"Percentage change depends on which period is the baseline.",solve:({old,next})=>[[["Period difference",next-old],["Earlier base",old]],100*(next-old)/old]}
];
const titles:Record<number,string>={
  "95": "Remainder after subtracting integers",
  "96": "Convert a binary integer to decimal",
  "97": "Place value and face value",
  "98": "Divisibility by eleven alternating sum",
  "99": "Largest multiple below a bound",
  "100": "Smallest prime-factor exponent for divisibility",
  "101": "Recover second number from GCD and LCM",
  "102": "Compare fractions by cross multiplication",
  "103": "Add fractions with unlike denominators",
  "104": "Recurring decimal with a two-digit block",
  "105": "Find the percentage represented by a part",
  "106": "Percentage change from unequal starting values",
  "107": "Find missing second percentage change",
  "108": "Profit after a fixed additional cost",
  "109": "Combined sales at equal selling prices",
  "110": "Discount followed by sales tax",
  "111": "Convert monthly term to annual interest",
  "112": "Half-yearly compounding",
  "113": "Population growth over multiple years",
  "114": "Scale a recipe by direct proportion",
  "115": "Ratio from difference between shares",
  "116": "Weighted mean using frequencies",
  "117": "Median of a sorted even-sized set",
  "118": "Alligation for two concentrations",
  "119": "Evaporation with conserved solute",
  "120": "Efficiency ratio from completion times",
  "121": "Two workers with a specified job size",
  "122": "Work rate with a changing team",
  "123": "Two inlets with different rates",
  "124": "Equal-time average speed",
  "125": "Convert speed between km/h and m/s",
  "126": "Opposite-direction trains crossing",
  "127": "Same-direction trains overtaking",
  "128": "Round-trip boat travel time",
  "129": "Past age difference remains constant",
  "130": "Solve a linear equation with parentheses",
  "131": "Discriminant and real-root count",
  "132": "Find common difference from two AP terms",
  "133": "Finite geometric series sum",
  "134": "Multiplication principle for independent choices",
  "135": "Choose an unordered triple",
  "136": "Arrangements with a required adjacent pair",
  "137": "Expected count of successes",
  "138": "Conditional probability from an intersection",
  "139": "Union probability with overlapping events",
  "140": "Independent events both occurring",
  "141": "Circumference with specified pi",
  "142": "Area of a circular sector",
  "143": "Cylinder volume with specified pi",
  "144": "Surface area of a cuboid",
  "145": "Similar figures and area scaling",
  "146": "Difference between two category totals",
  "147": "Compute missing category from total",
  "148": "Weighted price from revenue and quantity",
  "149": "Read a pie-chart central angle",
  "150": "Compare two periods using a growth rate"
};
export const quantClosureLabs:Demo[]=specs.map(s=>({id:"quant-closure-"+s.n,title:titles[s.n],purpose:s.rule,controls:s.controls,shortcut:s.rule,trap:s.trap,trace:(v)=>{
 const [stages,result]=s.solve(v);
 const frames:Frame[]=[{title:"Read the values",narration:"Identify the stated inputs before calculating.",cells:s.controls.map(x=>cell(x.label,v[x.key]))}];
 const accumulated:Stage[]=[];
 for(const stage of stages){accumulated.push(stage);frames.push({title:stage[0],narration:stage[0]+": "+show(stage[1])+". "+s.rule,cells:accumulated.map(([label,value],i)=>cell(label,value,i===accumulated.length-1))})}
 return [...frames,{title:"Result",narration:s.rule+" Numerical outputs are displayed to at most six decimal places.",cells:[cell("Answer",result,true)],output:show(result)}];
}}));
export const quantClosureBindings:Readonly<Record<string,string>>=Object.fromEntries(specs.map(s=>["kinetic.quant.extension."+String(s.n).padStart(3,"0")+".v3","quant-closure-"+s.n]));
