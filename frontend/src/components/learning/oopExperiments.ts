const balances=[
  {key:"a",label:"Initial balance A",initial:"10",help:"Whole-number balance from 0 to 1000."},
  {key:"b",label:"Initial balance B",initial:"20",help:"A distinct object with its own balance, from 0 to 1000."},
  {key:"amount",label:"Deposit amount",initial:"5",help:"A whole number from 0 to 1000."},
];
export const oopExperiments={
  "kinetic.oop.extension.016.v3":{engine:"objectBalances",title:"Keep two account objects independent",predictionLabel:"Predict balances A,B",resultLabel:"Balances A,B",fields:balances},
  "kinetic.oop.extension.017.v3":{engine:"guardedWithdrawal",title:"Protect an account invariant",predictionLabel:"Predict the final balance",resultLabel:"Final balance",fields:[{key:"balance",label:"Initial balance",initial:"50",help:"The account starts with 50 units."},{key:"amount",label:"Withdrawal amount",initial:"70",help:"Try an amount above the balance or a negative amount."},{key:"mode",label:"Update method",initial:"guarded",help:"Compare guarded and direct mutation."}]},
  "kinetic.oop.extension.018.v3":{engine:"javaAccessBoundary",title:"Choose a public access boundary",predictionLabel:"Predict allowed or blocked",resultLabel:"Modeled access",fields:[{key:"visibility",label:"Getter visibility",initial:"public",help:"The caller is another top-level class in the same package."},{key:"balance",label:"Private balance",initial:"50",help:"The getter reads this field inside its declaring class."}]},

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
