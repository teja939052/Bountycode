import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source examples, with bounded alterations on the same mechanism. */
export const pythonReferenceExperiments={
 "kinetic.python.001.v1":{
  engine:"pythonNames",title:"Names bind to list objects",predictionLabel:"Predict the list printed by a, such as [1,2]",resultLabel:"Printed list",
  fields:[
   {key:"initial",label:"Initial list element",initial:"1",help:"The authored example starts with a=[1]."},
   {key:"append",label:"Element appended through b",initial:"2",help:"The append mutates the object b references."},
   {key:"mode",label:"Binding strategy",initial:"alias",help:"Enter alias for b=a or copy for b=a.copy()."},
  ],
 },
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
 "kinetic.java.001.v1":{
  engine:"javaToolchain",title:"From Java source to a running class",predictionLabel:"Predict launched or not launched",resultLabel:"Sequence result",
  fields:[
   {key:"className",label:"Public class name",initial:"Hello",help:"Use an uppercase initial and up to 20 letters or digits."},
   {key:"toolchain",label:"Available tools",initial:"jdk",help:"Enter jdk or runtime; assume the class file is initially absent."},
  ],
 },
 "kinetic.java.023.v1":{
  engine:"javaHashLookup",title:"Hash codes narrow a lookup; equality selects the key",predictionLabel:"Predict the lookup value, or NULL",resultLabel:"Lookup result",
  fields:[
   {key:"insert",label:"Stored String key",initial:"id",help:"The authored map uses new String(\"id\"). Try Aa and BB for a collision."},
   {key:"lookup",label:"Lookup String key",initial:"id",help:"This is a separate String object. Compare equal and unequal contents."},
   {key:"value",label:"Stored integer",initial:"7",help:"The map contains one entry. Use a whole number from −1000 to 1000."},
  ],
 },
 "kinetic.java.011.v1":{
  engine:"javaPassByValue",title:"Follow an array reference through a Java call",predictionLabel:"Predict x[0] after the method returns",resultLabel:"Caller array element",
  fields:[
   {key:"initial",label:"Caller array's initial element",initial:"1",help:"The caller assigns a one-element array before invoking change(x)."},
   {key:"mutation",label:"Value written through the parameter",initial:"9",help:"The method first mutates a[0]."},
   {key:"replacement",label:"Element in the replacement array",initial:"5",help:"The method then reassigns its local parameter to a new array."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;

export const computationalThinkingExperiments={
 "kinetic.ct.029.v1":{
  engine:"prefixInvariant",title:"Track the sum of the processed prefix",predictionLabel:"Predict total before the chosen position",resultLabel:"Total before position",
  fields:[
   {key:"values",label:"Input values",initial:"3,5,2",help:"Enter one to eight comma-separated whole numbers between −1000 and 1000."},
   {key:"next",label:"Next position",initial:"3",help:"Use 1 for before the first item, or length + 1 for after the last."},
  ],
 },
 "kinetic.ct.004.v1":{
  engine:"reportDecomposition",title:"Decompose a report into testable steps",predictionLabel:"Predict the total before formatting",resultLabel:"Calculated total",
  fields:[
   {key:"values",label:"Report values",initial:"4,6,2",help:"Enter one to eight comma-separated whole numbers between −1000 and 1000."},
   {key:"style",label:"Report format",initial:"labeled",help:"Enter labeled or plain; formatting does not change the calculation."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;

export const cStringExperiments={
 "kinetic.c.025.v1":{
  engine:"cNullTerminator",title:"Follow the first NUL through a C char array",predictionLabel:"Predict strlen and sizeof, such as [2,5]",resultLabel:"strlen, sizeof",
  fields:[
   {key:"before",label:"Letters before the first NUL",initial:"ab",help:"Use zero to six lowercase letters."},
   {key:"after",label:"Letters after the first NUL",initial:"c",help:"Use zero to six lowercase letters; a final NUL is appended."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;

export const tcpAckExperiments={
 "kinetic.cn.016.v1":{
  engine:"tcpCumulativeAck",title:"Follow a cumulative TCP acknowledgment",predictionLabel:"Predict the ACK after the first arrival",resultLabel:"First cumulative ACK",
  fields:[
   {key:"arrival",label:"Arrival order",initial:"in_order",help:"Enter in_order for bytes 100–199, or gap_first for 150–199 before 100–149."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;

export const directionExperiments={
 "kinetic.reasoning.006.v1":{
  engine:"directionDisplacement",title:"Separate distance traveled from displacement",predictionLabel:"Predict the final coordinates, such as [0,4]",resultLabel:"Final position (east, north)",
  fields:[
   {key:"east",label:"East distance (km)",initial:"3",help:"Enter a whole number from 0 to 100."},
   {key:"north",label:"North distance (km)",initial:"4",help:"Enter a whole number from 0 to 100."},
   {key:"west",label:"West distance (km)",initial:"3",help:"Enter a whole number from 0 to 100."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;
