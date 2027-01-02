const balances=[
  {key:"a",label:"Initial balance A",initial:"10",help:"Whole-number balance from 0 to 1000."},
  {key:"b",label:"Initial balance B",initial:"20",help:"A distinct object with its own balance, from 0 to 1000."},
  {key:"amount",label:"Deposit amount",initial:"5",help:"A whole number from 0 to 1000."},
];
export const oopExperiments={
  "kinetic.oop.extension.027.v3":{"engine":"abstractShape","title":"Construct a concrete Shape","predictionLabel":"Predict area divided by π or blocked","resultLabel":"Area / π","fields":[{"key":"kind","label":"Class to construct","initial":"circle","help":"Try circle or shape."},{"key":"radius","label":"Circle radius","initial":"3","help":"Use a whole number from 1 to 100."}]},
  "kinetic.oop.extension.028.v3":{"engine":"printableContract","title":"Invoke a Printable implementation","predictionLabel":"Predict Invoice, Ticket or blocked","resultLabel":"Output","fields":[{"key":"kind","label":"Implementing class","initial":"invoice","help":"Try invoice, ticket, or missing."}]},
  "kinetic.oop.extension.029.v3":{"engine":"javaFinalRule","title":"Check final class inheritance","predictionLabel":"Predict allowed or blocked","resultLabel":"Decision","fields":[{"key":"target","label":"Declaration target","initial":"class","help":"Choose class or method."},{"key":"final","label":"Final modifier","initial":"yes","help":"Choose yes or no."},{"key":"action","label":"Operation","initial":"extend","help":"Try extend or mutate for class."}]},
  "kinetic.oop.extension.030.v3":{"engine":"javaFinalRule","title":"Compare final override and overload","predictionLabel":"Predict allowed or blocked","resultLabel":"Decision","fields":[{"key":"target","label":"Declaration target","initial":"method","help":"Choose class or method."},{"key":"final","label":"Final modifier","initial":"yes","help":"Choose yes or no."},{"key":"action","label":"Operation","initial":"override","help":"Try override or overload for method."}]},
  "kinetic.oop.extension.031.v3":{"engine":"javaBinding","title":"Select an overload by declared argument type","predictionLabel":"Predict base or derived","resultLabel":"Selected overload","fields":[{"key":"mode","label":"Binding mode","initial":"overload","help":"Choose overload, override or static."},{"key":"declared","label":"Declared argument type","initial":"base","help":"Choose base or derived."},{"key":"actual","label":"Actual argument object","initial":"derived","help":"Choose base or derived."}]},
  "kinetic.oop.extension.032.v3":{"engine":"javaBinding","title":"Dispatch an overridden instance method","predictionLabel":"Predict base or derived","resultLabel":"Selected implementation","fields":[{"key":"mode","label":"Binding mode","initial":"override","help":"Choose overload, override or static."},{"key":"declared","label":"Declared receiver type","initial":"base","help":"Choose base or derived."},{"key":"actual","label":"Actual receiver object","initial":"derived","help":"Choose base or derived."}]},
  "kinetic.oop.extension.033.v3":{"engine":"superValidation","title":"Preserve the base rule through super","predictionLabel":"Predict accepted or rejected","resultLabel":"Decision","fields":[{"key":"balance","label":"Balance","initial":"100","help":"Use a whole number from 0 to 1000."},{"key":"amount","label":"Withdrawal","initial":"70","help":"Use a whole number from −1000 to 1000."},{"key":"limit","label":"Additional subclass limit","initial":"60","help":"Use a whole number from 0 to 1000."}]},
  "kinetic.oop.extension.034.v3":{"engine":"shapeReference","title":"Upcast a shape without changing identity","predictionLabel":"Predict actual object type","resultLabel":"Object type","fields":[{"key":"mode","label":"Conversion mode","initial":"upcast","help":"Choose upcast or downcast."},{"key":"actual","label":"Actual object","initial":"circle","help":"Choose circle or square."},{"key":"target","label":"Narrow target if downcasting","initial":"square","help":"Choose circle or square."}]},
  "kinetic.oop.extension.035.v3":{"engine":"shapeReference","title":"Check a runtime downcast","predictionLabel":"Predict allowed or blocked","resultLabel":"Decision","fields":[{"key":"mode","label":"Conversion mode","initial":"downcast","help":"Choose upcast or downcast."},{"key":"actual","label":"Actual object","initial":"square","help":"Choose circle or square."},{"key":"target","label":"Requested narrower type","initial":"circle","help":"Choose circle or square."}]},
  "kinetic.oop.extension.036.v3":{"engine":"covariantReturn","title":"Check a covariant override return","predictionLabel":"Predict allowed or blocked","resultLabel":"Decision","fields":[{"key":"type","label":"Override return type","initial":"circle","help":"Try shape, circle or unrelated."}]},
  "kinetic.oop.extension.037.v3":{"engine":"javaBinding","title":"Resolve a hidden static method","predictionLabel":"Predict base or derived","resultLabel":"Selected static implementation","fields":[{"key":"mode","label":"Binding mode","initial":"static","help":"Choose overload, override or static."},{"key":"declared","label":"Declared reference type","initial":"base","help":"Choose base or derived."},{"key":"actual","label":"Actual object type","initial":"derived","help":"Choose base or derived."}]},
  "kinetic.oop.extension.038.v3":{"engine":"shapeCollection","title":"Dispatch areas through a shared shape interface","predictionLabel":"Predict square area,π coefficient","resultLabel":"Area parts","fields":[{"key":"sides","label":"Shape dimensions","initial":"square:3,circle:2","help":"Enter square:side or circle:radius. Predict total square area and total circle π coefficient as two integers."}]},

  "kinetic.oop.extension.023.v3":{"engine":"pointConstruction","title":"Choose a Point constructor by its arguments","predictionLabel":"Predict coordinates x,y","resultLabel":"Point coordinates","fields":[{"key":"form","label":"Constructor form","initial":"coordinates","help":"Enter default or coordinates."},{"key":"x","label":"X coordinate","initial":"3","help":"Enter a whole number from −1000 to 1000."},{"key":"y","label":"Y coordinate","initial":"-2","help":"Enter a whole number from −1000 to 1000."}]},
  "kinetic.oop.extension.024.v3":{"engine":"pointConstruction","title":"Delegate the default Point constructor","predictionLabel":"Predict coordinates x,y","resultLabel":"Point coordinates","fields":[{"key":"form","label":"Constructor form","initial":"default","help":"Point() delegates to this(0,0); coordinates calls the two-argument constructor."},{"key":"x","label":"X argument if supplied","initial":"7","help":"Enter a whole number from −1000 to 1000; the default constructor uses 0."},{"key":"y","label":"Y argument if supplied","initial":"4","help":"Enter a whole number from −1000 to 1000; the default constructor uses 0."}]},
  "kinetic.oop.extension.025.v3":{"engine":"namedMoneyFactory","title":"Construct money through a named factory","predictionLabel":"Predict paise or rejected","resultLabel":"Factory result","fields":[{"key":"rupees","label":"Whole rupees","initial":"100","help":"The example factory rejects negative amounts. One rupee equals 100 paise."}]},
  "kinetic.oop.extension.026.v3":{"engine":"requestBuilder","title":"Build a request from staged configuration","predictionLabel":"Predict built or rejected","resultLabel":"Build result","fields":[{"key":"url","label":"HTTP(S) URL","initial":"https://example.com","help":"The model validates a bounded URL shape and sends no request."},{"key":"timeout","label":"Timeout in milliseconds","initial":"1000","help":"Zero is rejected by this example policy."},{"key":"header","label":"Optional header","initial":"Accept: application/json","help":"Optional text up to 80 characters; no request is sent."}]},

  "kinetic.oop.extension.022.v3":{engine:"orderCancel",title:"Cancel an order through a domain operation",predictionLabel:"Predict status,time (for example cancelled,100)",resultLabel:"Status,time",fields:[
    {key:"status",label:"Starting status",initial:"open",help:"This example allows cancellation only for open orders. Try open, shipped, or cancelled."},
    {key:"time",label:"Requested cancellation time",initial:"100",help:"Use a positive whole number as a teaching time marker."},
    {key:"previousTime",label:"Existing cancellation time",initial:"50",help:"Used only when the starting order is already cancelled."}]},

  "kinetic.oop.extension.020.v3":{engine:"getterExposure",title:"Read a balance without a setter",predictionLabel:"Predict the account balance",resultLabel:"Account balance",fields:[
    {key:"mode",label:"Getter mode",initial:"value",help:"Value represents a numeric getter with no setter."},
    {key:"initial",label:"Initial balance",initial:"50",help:"The private numeric balance."},
    {key:"change",label:"Amount added to caller's variable",initial:"10",help:"Changing a copied number does not change the account."}]},
  "kinetic.oop.extension.021.v3":{engine:"getterExposure",title:"Protect a mutable list",predictionLabel:"Predict the internal list size",resultLabel:"Internal list size",fields:[
    {key:"mode",label:"Getter mode",initial:"copy",help:"Compare copy with alias. This models adding elements, not mutating shared elements."},
    {key:"initial",label:"Initial list size",initial:"2",help:"Number of elements stored inside the object."},
    {key:"change",label:"Elements added by caller",initial:"1",help:"A defensive copy keeps additions separate from the internal list."}]},

  "kinetic.oop.extension.019.v3":{engine:"guardedWithdrawal",title:"Guard the account invariant",predictionLabel:"Predict the final balance",resultLabel:"Final balance",fields:[
    {key:"balance",label:"Initial balance",initial:"50",help:"Use a nonnegative whole number."},
    {key:"amount",label:"Withdrawal amount",initial:"70",help:"An excessive or negative withdrawal is rejected before mutation."},
    {key:"mode",label:"Update method",initial:"guarded",help:"Compare guarded withdrawal with direct mutation."}]},

  "kinetic.oop.extension.016.v3":{engine:"javaMemberAccess",title:"Check private field access",predictionLabel:"Predict allowed or blocked",resultLabel:"Access",fields:[
    {key:"modifier",label:"Member modifier",initial:"private",help:"Try private, protected, package, or public."},
    {key:"context",label:"Caller context",initial:"same package",help:"Try declaring class, same package, outside subclass, or outside unrelated."}]},
  "kinetic.oop.extension.017.v3":{engine:"javaMemberAccess",title:"Check protected subclass access",predictionLabel:"Predict allowed or blocked",resultLabel:"Access",fields:[
    {key:"modifier",label:"Member modifier",initial:"protected",help:"Protected also permits access within the same package."},
    {key:"context",label:"Caller context",initial:"outside subclass",help:"The cross-package subclass accesses its inherited member through its own receiver."}]},
  "kinetic.oop.extension.018.v3":{engine:"javaMemberAccess",title:"Check package-private access",predictionLabel:"Predict allowed or blocked",resultLabel:"Access",fields:[
    {key:"modifier",label:"Member modifier",initial:"package",help:"Package represents a member declared without an access modifier."},
    {key:"context",label:"Caller context",initial:"same package",help:"Compare same package with outside subclass or outside unrelated."}]},


  "kinetic.oop.extension.011.v3":{engine:"objectBalances",title:"Change one account, inspect both objects",predictionLabel:"Predict balances A,B",resultLabel:"Balances A,B",fields:balances},
  "kinetic.oop.extension.012.v3":{engine:"classCounter",title:"Follow one shared construction counter",predictionLabel:"Predict Account.created",resultLabel:"Accounts constructed",fields:[
    {key:"count",label:"Accounts to construct",initial:"3",help:"Use 0–8 instances."},
    {key:"drop",label:"Array references to clear",initial:"1",help:"Use 0 up to the number constructed. Clearing references does not decrement this counter."},
  ]},
  "kinetic.oop.extension.013.v3":{engine:"instanceReceiver",title:"Follow the receiver into deposit",predictionLabel:"Predict balances A,B",resultLabel:"Balances A,B",fields:[...balances,{key:"receiver",label:"Receiver object",initial:"b",help:"Enter a or b. target refers to that existing object."}]},
  "kinetic.oop.extension.014.v3":{engine:"guardedWithdrawal",title:"Compare a guarded method with direct mutation",predictionLabel:"Predict the final balance",resultLabel:"Final balance",fields:[
    {key:"balance",label:"Initial balance",initial:"50",help:"Whole number from 0 to 1000."},
    {key:"amount",label:"Withdrawal amount",initial:"70",help:"Use −1000 to 1000. Try an excessive amount or a negative request."},
    {key:"mode",label:"Update method",initial:"guarded",help:"Enter guarded or direct. The guarded method rejects negative or excessive withdrawals."},
  ]},
  "kinetic.oop.extension.015.v3":{engine:"javaAccessBoundary",title:"Inspect a Java getter's access boundary",predictionLabel:"Predict allowed or blocked",resultLabel:"Modeled access",fields:[
    {key:"visibility",label:"Getter visibility",initial:"public",help:"Enter public or private. Main is a different top-level class in the same package."},
    {key:"balance",label:"Private balance",initial:"50",help:"Use 0–1000. The getter reads the field from inside its declaring class."},
  ]},
};
export function oopProfile(lessonId:string) {return oopExperiments[lessonId as keyof typeof oopExperiments];}
