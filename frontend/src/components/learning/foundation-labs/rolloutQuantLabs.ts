import type {Demo,Frame} from "./rolloutActivityModel";
import {control as c,frame as f,lab,number as num} from "./rolloutActivityModel";
const q=(n:number,title:string,rule:string,controls:Demo["controls"],trace:Demo["trace"],trap:string)=>lab("quant-"+num(n),title,rule,controls,trace,trap);
const percentage=(n:number,base:number,a:number,b:number)=>q(n,"Successive percentage changes","Apply each signed change to the current amount.",[c("base","Starting amount",50,600,base),c("a","First change (%)",-80,80,a),c("b","Second change (%)",-80,80,b)],({base,a,b})=>{
 const first=base*(100+a)/100,last=first*(100+b)/100;
 return [{...f("Starting amount","The original amount is the first percentage base.",{Amount:base}),visual:{kind:"bars",bars:[{label:"Original",value:base}]}},
 {...f("First change","Multiply by the first factor.",{Factor:(100+a)/100,Amount:first}),visual:{kind:"bars",bars:[{label:"Original",value:base},{label:"After first",value:first}]}},
 {...f("Second change","The new amount is now the base.",{Factor:(100+b)/100,Amount:last},last),visual:{kind:"bars",bars:[{label:"Original",value:base},{label:"After first",value:first},{label:"After second",value:last}]}}];
},"Do not add signed percentages when the base changes.");
const rate=(n:number,title:string,rule:string,controls:Demo["controls"],solve:(v:Record<string,number>)=>[Record<string,unknown>,Record<string,unknown>,number|string])=>q(n,title,rule,controls,v=>{
 const [start,calc,output]=solve(v);return [f("Represent the job","Express work as a fraction of one whole job.",start),f("Combine rates",rule,calc),f("Result","Check units before interpreting the result.",{Result:output},output,"timeline")];
},"Combine work per unit time, not completion times.");
const compare=(n:number,title:string,rule:string,controls:Demo["controls"],solve:(v:Record<string,number>)=>[Record<string,unknown>,Record<string,unknown>,number|string])=>q(n,title,rule,controls,v=>{
 const [table,calculation,result]=solve(v);return [f("Read the table","Identify the quantities required by the question.",table,undefined,"relation"),f("Calculate",rule,calculation),f("Interpret","The result uses the displayed quantities and units.",{Result:result},result)];
},"Do not compare raw totals when the question asks for a rate.");
const geometry=(n:number,title:string,rule:string,controls:Demo["controls"],solve:(v:Record<string,number>)=>[Record<string,unknown>,Record<string,unknown>,number])=>q(n,title,rule,controls,v=>{
 const [dimensions,calc,out]=solve(v);
 const visual={kind:"shape" as const,shape:n===18?"cube" as const:n===19?"triangle" as const:"rectangle" as const,width:v.a??v.k,height:v.b??v.k};
 return [{...f("Dimensions","Read the side lengths or scale factor.",dimensions,undefined,"relation"),visual}, {...f("Apply the formula",rule,calc),visual}, {...f("Result","Check whether the result is a length, area, volume or ratio.",{Result:out},out),visual}];
},"Use the exponent appropriate to the measurement; length, area and volume scale differently.");
const powers=(n:number,title:string,rule:string,controls:Demo["controls"],solve:(v:Record<string,number>)=>[Record<string,unknown>,Record<string,unknown>,number])=>q(n,title,rule,controls,v=>{
 const [start,calc,out]=solve(v);return [f("Prime factorization","Represent the number using prime powers.",start,undefined,"relation"),f("Compare exponents",rule,calc),f("Result","Apply the selected powers.",{Result:out},out)];
},"Prime exponents, not the raw digits, determine divisibility.");
export const rolloutQuantLabs:Demo[]=[
 percentage(1,100,20,-20),percentage(2,200,10,10),percentage(3,500,-10,-20),
 q(4,"Undo a percentage increase","Divide the final value by the growth factor.",[c("final","Final price",100,600,250),c("pct","Increase (%)",0,100,25)],({final,pct})=>[f("Known final price","The final price already includes the increase.",{Price:final}),f("Reverse multiplier","Divide rather than subtract.",{Factor:1+pct/100,Original:final/(1+pct/100)},final/(1+pct/100))],"A percentage decrease of the same size does not undo a percentage increase."),
 q(5,"Recover from a loss","Compute the increase relative to the reduced value.",[c("loss","Loss (%)",0,90,50)],({loss})=>[f("Original base","Start with 100 units.",{Original:100}),f("After loss","The recovery base has changed.",{Reduced:100-loss}),f("Recovery percentage","Divide the loss by the reduced amount.",{Increase:100*loss/(100-loss)},100*loss/(100-loss))],"The percentage required to recover is not generally the lost percentage."),
 rate(6,"Two workers","Add both positive rates.",[c("a","A days",1,20,6),c("b","B days",1,20,3)],({a,b})=>[{A:1/a,B:1/b},{Combined:1/a+1/b},1/(1/a+1/b)]),
 rate(7,"Fill and drain","Subtract the drain rate from the fill rate.",[c("a","Fill hours",1,12,4),c("b","Drain hours",1,20,12)],({a,b})=>[{Fill:1/a,Drain:1/b},{Net:1/a-1/b},b>a?1/(1/a-1/b):"cannot fill"]),
 rate(8,"Partial work","Multiply elapsed time by the rate, capped at a complete job.",[c("a","Total days",1,16,8),c("t","Elapsed days",0,16,2)],({a,t})=>[{Days:a,Elapsed:t},{Rate:1/a},Math.min(1,t/a)]),
 rate(9,"Remaining work","Divide the remaining fraction by combined work per day.",[c("done","Completed percent",0,100,50),c("days","Whole job days",1,20,10)],({done,days})=>[{Completed:done/100,Remaining:1-done/100},{Rate:1/days},(1-done/100)*days]),
 rate(10,"Missing worker rate","Subtract A's rate from the combined rate.",[c("both","Together days",1,12,4),c("a","A alone days",1,20,12)],({both,a})=>[{Together:1/both,A:1/a},{B:1/both-1/a},a>both?1/(1/both-1/a):"no positive B rate"]),
 compare(11,"Absolute change","Subtract January sales from February sales.",[c("a","January",0,100,40),c("b","February",0,100,55)],({a,b})=>[{January:a,February:b},{Difference:b-a},b-a]),
 compare(12,"Relative change","Divide the difference by the original sales.",[c("a","Original",1,100,40),c("b","New",0,100,50)],({a,b})=>[{Original:a,New:b},{Difference:b-a,Base:a},100*(b-a)/a]),
 compare(13,"Category share","Divide the selected count by the total.",[c("a","Category A",0,100,30),c("b","Category B",1,100,70)],({a,b})=>[{A:a,B:b},{Total:a+b},100*a/(a+b)]),
 compare(14,"Weighted mean","Divide the total value of all orders by their total count.",[c("a","100-rupee orders",1,10,2),c("b","200-rupee orders",1,10,3)],({a,b})=>[{OrdersA:a,OrdersB:b},{Value:100*a+200*b,Count:a+b},(100*a+200*b)/(a+b)]),
 compare(15,"Compare accuracy","Compare correct/attempted, not correct counts.",[c("a","A correct out of 24",0,24,18),c("b","B correct out of 30",0,30,20)],({a,b})=>[{A:a+"/24",B:b+"/30"},{APercent:100*a/24,BPercent:100*b/30},a*30===b*24?"tie":a*30>b*24?"A":"B"]),
 geometry(16,"Rectangle area","Multiply length by width.",[c("a","Length (cm)",1,12,8),c("b","Width (cm)",1,12,3)],({a,b})=>[{Length:a,Width:b},{Formula:a+" × "+b},a*b]),
 geometry(17,"Square scaling","Area scales with the square of the side factor.",[c("k","Side scale",1,6,2)],({k})=>[{OriginalSide:1,NewSide:k},{AreaFactor:k+"²"},k*k]),
 geometry(18,"Cube scaling","Volume scales with the cube of the side factor.",[c("k","Side scale",1,6,3)],({k})=>[{OriginalSide:1,NewSide:k},{VolumeFactor:k+"³"},k*k*k]),
 geometry(19,"Triangle area","Use half the product of base and perpendicular height.",[c("a","Base (cm)",1,15,10),c("b","Height (cm)",1,15,6)],({a,b})=>[{Base:a,Height:b},{RectangleArea:a*b},a*b/2]),
 geometry(20,"Rectangle perimeter","Add all four sides.",[c("a","Length (cm)",1,15,9),c("b","Width (cm)",1,15,4)],({a,b})=>[{Length:a,Width:b},{Sides:a+"+"+b+"+"+a+"+"+b},2*(a+b)]),
 powers(21,"Divisor count","Multiply each exponent plus one.",[c("a","Exponent of 2",0,8,2),c("b","Exponent of 3",0,8,1)],({a,b})=>[{Number:2**a*3**b},{Choices2:a+1,Choices3:b+1},(a+1)*(b+1)]),
 powers(22,"Complete a perfect square","Supply one additional factor for each odd exponent.",[c("a","Exponent of 2",0,8,3),c("b","Exponent of 3",0,8,2)],({a,b})=>[{Number:2**a*3**b},{Missing2:a%2,Missing3:b%2},2**(a%2)*3**(b%2)]),
 ...[23,24].map(n=>powers(n,n===23?"Greatest common divisor":"Least common multiple",n===23?"Choose the minimum exponent for each prime.":"Choose the maximum exponent for each prime.",[c("a","First power of 2",0,5,n===23?3:2),c("b","First power of 3",0,5,1),c("d","Second power of 2",0,5,1),c("e","Second power of 3",0,5,2)],({a,b,d,e})=>{const pick=n===23?Math.min:Math.max,x=pick(a,d),y=pick(b,e);return [{First:2**a*3**b,Second:2**d*3**e},{Power2:x,Power3:y},2**x*3**y]})),
 powers(25,"Trailing zeros","Each trailing zero needs a pair of factors 2 and 5.",[c("a","Exponent of 2",0,8,4),c("b","Exponent of 5",0,8,2)],({a,b})=>[{Number:2**a*5**b*3},{Pairs:Math.min(a,b)},Math.min(a,b)])
];
