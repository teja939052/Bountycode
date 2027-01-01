export const representationExperiments={
  "kinetic.beginner.absolute-data-representation.01.v3":{
    engine:"decimalNotation",title:"Weigh each decimal digit",predictionLabel:"Predict the decimal value",resultLabel:"Decimal value",
    fields:[{key:"digits",label:"Decimal digits",initial:"345",help:"Use 1–8 decimal digits. Leading zeros are allowed."}],
  },
  "kinetic.beginner.absolute-data-representation.02.v3":{
    engine:"binaryNotation",title:"Weigh each binary digit",predictionLabel:"Predict the decimal value",resultLabel:"Decimal value",
    fields:[{key:"digits",label:"Binary digits",initial:"1011",help:"Use 1–8 binary digits. An optional 0b prefix is accepted."}],
  },
  "kinetic.beginner.absolute-data-representation.03.v3":{
    engine:"hexadecimalNotation",title:"Weigh each hexadecimal digit",predictionLabel:"Predict the decimal value",resultLabel:"Decimal value",
    fields:[{key:"digits",label:"Hexadecimal digits",initial:"2F",help:"Use 1–8 hexadecimal digits, 0–9 or A–F. An optional 0x prefix is accepted."}],
  },
  "kinetic.beginner.absolute-data-representation.04.v3":{
    engine:"utf8Encoding",title:"Encode code points as UTF-8 bytes",predictionLabel:"Predict the UTF-8 byte count",resultLabel:"UTF-8 bytes",
    fields:[{key:"text",label:"Text to encode",initial:"Aé😀",help:"Use up to 16 Unicode code points. Combining marks are separate code points. Empty text is allowed."}],
  },
};
export function representationProfile(lessonId:string){
  return representationExperiments[lessonId as keyof typeof representationExperiments];
}
