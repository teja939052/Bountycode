// Deterministic C integer-promotion lesson model under the authored
// 8-bit unsigned char / 32-bit int assumptions. It does not compile code.
const integer=(value,label,min,max)=>{
  if(typeof value==='string'&&!value.trim())throw Error(`Enter ${label}.`);
  const number=Number(value);
  if(!Number.isSafeInteger(number)||number<min||number>max)throw Error(`${label} must be a whole number from ${min} to ${max}.`);
  return number;
};
const destination=value=>{
  const result=String(value??'unsigned char');
  if(!['int','unsigned char'].includes(result))throw Error('Choose int or unsigned char destination.');
  return result;
};
const frame=(title,detail,headers,rows,stage)=>({title,detail,cells:[],headers,rows,stage});

export const cIntegerPromotions={
  cIntegerPromotions(input){
    const a=integer(input.a,'the first unsigned char value',0,255);
    const b=integer(input.b,'the second unsigned char value',0,255);
    const target=destination(input.destination);
    const promotedSum=a+b;
    const stored=target==='int'?promotedSum:promotedSum%256;
    const frames=[
      frame('Store the operands','Each source object is an 8-bit unsigned char; these stored types do not determine the arithmetic type.',
        ['Object','Declared type','Stored value'],[['a','unsigned char',a],['b','unsigned char',b]],'declaration'),
      frame('Apply integer promotions','Both unsigned-char values fit in a 32-bit int, so each operand promotes to int before addition.',
        ['Expression','Promoted type','Value'],[[`${a} + ${b}`,'int',promotedSum]],'promotion'),
      frame('Convert only at assignment',target==='int'
        ?'The destination is int, so the promoted result is stored without narrowing.'
        :'The result is converted to 8-bit unsigned char; the stored value is the result modulo 256.',
        ['Destination type','Promoted result','Stored value'],[[target,promotedSum,stored]],'conversion'),
    ];
    return {frames,result:{a,b,promotedType:'int',sum:promotedSum,destinationType:target,stored}};
  },
};
