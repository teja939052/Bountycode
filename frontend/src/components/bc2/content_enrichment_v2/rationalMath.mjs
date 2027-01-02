// Exact BigInt ratio utilities shared by bounded quantitative teaching leaves.
// They are arithmetic helpers, not a new learning or grading runtime.
export function reduceRatio(numerator,denominator){
 if(typeof numerator!=='bigint'||typeof denominator!=='bigint'||denominator<=0n)throw Error('An exact ratio requires an integer numerator and positive denominator.');
 let a=numerator<0n?-numerator:numerator,b=denominator;
 while(b){[a,b]=[b,a%b]}
 return [numerator/a,denominator/a];
}
export function ratioText(numerator,denominator){
 const [n,d]=reduceRatio(numerator,denominator);
 return d===1n?String(n):`${n}/${d}`;
}
