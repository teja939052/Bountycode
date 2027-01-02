import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source examples, with bounded alterations on the same mechanism. */
export const pythonReferenceExperiments={
 "kinetic.python.018.v1":{
  engine:"pythonComprehension",title:"Filter before transforming a list",predictionLabel:"Predict the resulting list, such as [1,4]",resultLabel:"Resulting list",
  fields:[
   {key:"stop",label:"Exclusive stop in range()",initial:"5",help:"Use 0–32. The authored example visits zero through four."},
   {key:"filter",label:"Keep inputs",initial:"even",help:"Enter even, odd or all. Only retained inputs are squared."},
  ],
 },
 "kinetic.python.021.v1":{
  engine:"pythonDefaultList",title:"Follow the lifetime of a default list",predictionLabel:"Predict the last printed list, such as [1,2]",resultLabel:"Last printed list",
  fields:[
   {key:"mode",label:"Default argument strategy",initial:"shared",help:"Enter shared for items=[] or fresh for items=None with a new list inside the function."},
   {key:"values",label:"Values passed to successive calls",initial:"1,2",help:"Use one to eight comma-separated whole numbers; every call omits items."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;
export const javaReferenceExperiments={
 "kinetic.java.011.v1":{
  engine:"javaPassByValue",title:"Follow an array reference through a Java call",predictionLabel:"Predict x[0] after the method returns",resultLabel:"Caller array element",
  fields:[
   {key:"initial",label:"Caller array's initial element",initial:"1",help:"The caller assigns a one-element array before invoking change(x)."},
   {key:"mutation",label:"Value written through the parameter",initial:"9",help:"The method first mutates a[0]."},
   {key:"replacement",label:"Element in the replacement array",initial:"5",help:"The method then reassigns its local parameter to a new array."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;
