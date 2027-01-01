function positional(input,base){
  let digits=String(input.digits).trim().toUpperCase();
  if(base===16&&digits.startsWith("0X"))digits=digits.slice(2);
  if(base===2&&digits.startsWith("0B"))digits=digits.slice(2);
  const values=Array.from(digits,character=>parseInt(character,16));
  if(!/^[0-9A-F]{1,8}$/.test(digits)||values.some(value=>value>=base)){
    throw Error(`Use 1–8 digits valid in base ${base}.`);
  }
  let total=0;
  const frames=values.map((value,index)=>{
    const exponent=values.length-index-1,weight=base**exponent,contribution=value*weight;
    total+=contribution;
    return {
      title:`Read digit ${digits[index]} at position ${exponent}`,
      detail:`Multiply the digit value by ${base}^${exponent}, then add its contribution.`,
      cells:[
        {label:"Digit",value:`${digits[index]} = ${value}`,active:true},
        {label:"Place weight",value:String(weight),active:true},
        {label:"Contribution",value:String(contribution),active:true},
        {label:"Running decimal value",value:String(total),active:true},
      ],
    };
  });
  return {frames,result:total};
}

function utf8Encoding(input){
  const text=String(input.text),characters=Array.from(text);
  if(characters.length>16)throw Error("Use at most 16 Unicode code points.");
  if(characters.some(character=>{
    const point=character.codePointAt(0);
    return point>=0xD800&&point<=0xDFFF;
  }))throw Error("Use complete Unicode characters. An unpaired surrogate is not a Unicode scalar value.");
  const frames=[],bytes=[];
  for(const [index,character] of characters.entries()){
    const encoded=Array.from(new TextEncoder().encode(character));
    bytes.push(...encoded);
    frames.push({
      title:`Encode code point ${index+1}`,
      detail:"UTF-8 encodes this Unicode scalar value as one to four bytes. JavaScript UTF-16 code units are shown separately.",
      cells:[
        {label:"Character",value:character,active:true},
        {label:"Unicode code point",value:"U+"+character.codePointAt(0).toString(16).toUpperCase().padStart(4,"0"),active:true},
        {label:"UTF-16 code units",value:String(character.length),active:true},
        {label:"This UTF-8 sequence",value:encoded.map(byte=>byte.toString(16).toUpperCase().padStart(2,"0")).join(" "),active:true},
        {label:"Total UTF-8 bytes",value:String(bytes.length),active:true},
      ],
    });
  }
  if(!frames.length)frames.push({title:"Empty text",detail:"The empty string encodes to zero UTF-8 bytes.",cells:[{label:"Total UTF-8 bytes",value:"0",active:false}]});
  return {frames,result:bytes.length,bytes};
}
export const representation={
  decimalNotation:input=>positional(input,10),
  binaryNotation:input=>positional(input,2),
  hexadecimalNotation:input=>positional(input,16),
  utf8Encoding,
};
