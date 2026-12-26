// Original quantitative practice candidates, not approved assessments.
// Reference checks intentionally follow a different calculation path.
export function registerQuantCompletion(add) {
  const gcd=(a,b)=>b?gcd(b,a%b):a;
  const fraction=(n,d)=>{const g=gcd(n,d);return `${n/g}/${d/g}`;};
  add("quant-mixture-target-volume","aptitude.mixtures_alligation","relation",i=>{
    const low=25+3*i,high=low+12+4*(i%3),total=40+4*i,required=total/4,target=low+(high-low)/4;
    const weighted=(low*(total-required)+high*required)/total;
    return [`A tank contains exactly ${total} litres blended from liquids costing ₹${low}/L and ₹${high}/L. The target weighted cost is ₹${target}/L. How many litres must be the higher-cost liquid?`,required,weighted===target?required:-1,
    "Let h be high-cost litres; the low-cost amount is total minus h.",
    "Weighted average = (low-cost price × low litres + high-cost price × high litres)/total litres.",
    {"Cheap ₹/L":low,"Expensive ₹/L":high,"Target ₹/L":target,"Total L":total},{"High-cost L":required,"Low-cost L":total-required},
    [total-required,total/2,required+2]];
  });
  add("quant-two-year-compound-unequal-rates","aptitude.compound_interest","flow",i=>{
    const principal=1000*(i+2),first=5+5*(i%5),second=10+5*(Math.floor(i/5)%4);
    const final=principal*(100+first)*(100+second)/10000,interest=final-principal;
    const year1=principal*first/100,year2=(principal+year1)*second/100;
    return [`₹${principal} earns annual compound interest at ${first}% in year 1 and ${second}% in year 2, compounded at each year-end. What is the total interest in rupees after two years?`,interest,year1+year2,
    "Apply the second year's percentage to the updated balance, not the original principal.",
    "Compute year-1 interest, add it to the principal, then apply year-2 interest to the new balance.",
    {Principal:principal,"Year 1 %":first,"Year 2 %":second},{"Year 1 interest":year1,"Year 2 interest":year2,"Total interest":interest},
    [principal*(first+second)/100,final,interest+principal/100]];
  });
  add("quant-three-club-union","aptitude.quantitative","relation",i=>{
    const A=40+i,B=35+i,C=30+i,AB=13+i%3,AC=11+i%4,BC=9+i%2,ABC=4+i%2;
    const union=A+B+C-AB-AC-BC+ABC;
    const exclusive=A-AB-AC+ABC+B-AB-BC+ABC+C-AC-BC+ABC;
    const check=exclusive+(AB-ABC)+(AC-ABC)+(BC-ABC)+ABC;
    return [`A survey reports ${A} students in Art, ${B} in Books and ${C} in Coding. Pairwise overlap counts (including those in all three) are Art∩Books=${AB}, Art∩Coding=${AC}, Books∩Coding=${BC}; ${ABC} are in all three. How many joined at least one club?`,union,check,
    "Sum all three clubs, subtract each pairwise overlap, and add the triple overlap back once.",
    "Each person in two clubs appears twice in the first sum; each in three appears three times, then is subtracted three times.",
    {Art:A,Books:B,Coding:C,"Art∩Books":AB,"Art∩Coding":AC,"Books∩Coding":BC,"All three":ABC},{Union:union},
    [A+B+C,A+B+C-AB-AC-BC,union+ABC]];
  });
  add("quant-two-red-without-replacement","aptitude.probability","relation",i=>{
    const red=4+i,blue=3+i%6,total=red+blue;
    const answer=fraction(red*(red-1),total*(total-1));
    let successes=0,possible=0;
    for(let a=0;a<total;a++)for(let b=a+1;b<total;b++){possible++;if(a<red&&b<red)successes++;}
    const check=fraction(successes,possible);
    return [`A bag has ${red} red and ${blue} blue balls. Two different balls are drawn uniformly without replacement. What is the probability that both are red? Give the simplified fraction.`,answer,check,
    "The second draw has one fewer red ball and one fewer total ball after the first red draw.",
    "Multiply red/total by (red−1)/(total−1), then reduce the fraction.",
    {Red:red,Blue:blue,"Total balls":total},{"Red then red":`${red}/${total} × ${red-1}/${total-1}`,Probability:answer},
    [fraction(red,total),fraction(red*red,total*total),fraction((red-1)*(red-2),(total-1)*(total-2))]];
  });
}
