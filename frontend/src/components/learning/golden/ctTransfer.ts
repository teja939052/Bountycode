/** New-context FORMATIVE tasks. These are not private independent assessments. */
export type TransferTask = {prompt:string;options:readonly string[];answer:string;reason:string};
export const TRANSFER_TASKS: Readonly<Record<string,readonly TransferTask[]>> = {
 "GL-001-001":[
  {prompt:"A library must check a borrower is eligible, scan a book, then issue the loan. Eligibility failed. What should happen?",options:["Issue the loan anyway","Do not issue the loan","Ignore the eligibility result"],answer:"Do not issue the loan",reason:"Issuing the loan depends on eligibility and a scanned book; a failed prerequisite blocks the dependent task."},
  {prompt:"A parcel requires an address label and a payment confirmation before dispatch. Which action has both prerequisites?",options:["Write the address","Confirm payment","Dispatch the parcel"],answer:"Dispatch the parcel",reason:"Label creation and payment can be separate tasks; dispatch must wait for both."}],
 "GL-001-002":[
  {prompt:"Each notebook costs ₹15, with no extra fees. What do eight notebooks cost?",options:["₹23","₹120","₹15"],answer:"₹120",reason:"The reusable rule is quantity × unit price: 8 × 15 = 120."},
  {prompt:"A printer charges ₹4 per page. A 7-page job and a 12-page job use the same rule. What is the second cost?",options:["₹48","₹28","₹16"],answer:"₹48",reason:"The quantity changes, not the per-page rule: 12 × 4."}],
 "GL-001-003":[
  {prompt:"A library finds a book by its unique catalogue ID. Which information is essential to match it?",options:["Cover color","Catalogue ID","Shelf paint color"],answer:"Catalogue ID",reason:"The stated search goal depends on the unique ID. Other properties might matter for a different goal."},
  {prompt:"Delivery price depends only on weight and a fixed price per kg. Which two fields should the calculator receive?",options:["Weight and rate","Color and customer name","Address and color"],answer:"Weight and rate",reason:"The abstraction keeps the fields necessary for this price calculation."}],
 "GL-001-004":[
  {prompt:"A temperature converter must read Celsius, calculate Fahrenheit, then display it. Choose the valid order.",options:["Display, read, calculate","Read, calculate, display","Calculate, display, read"],answer:"Read, calculate, display",reason:"The calculation requires the input; display requires the calculated result."},
  {prompt:"To find the smaller of two supplied values, what must happen before selecting an output?",options:["Compare the values","Print a random value","Discard both inputs"],answer:"Compare the values",reason:"A well-defined comparison determines which value is smaller; equality can return either equal value."}],
 "GL-001-005":[
  {prompt:"A program converts 3 minutes into seconds. What is its output?",options:["3 minutes","180 seconds","60 minutes"],answer:"180 seconds",reason:"3 is the input; multiplying by 60 is processing; 180 seconds is the output."},
  {prompt:"A calculator receives 8 and 5 and is asked to subtract the second from the first. What is the output?",options:["8 and 5","13","3"],answer:"3",reason:"The input values are 8 and 5. The requested processing is 8 − 5."}],
 "GL-001-006":[
  {prompt:"A player starts with 10 coins, spends 4, then earns 7. How many coins remain?",options:["13","17","6"],answer:"13",reason:"The first event changes 10 to 6. The next event uses 6, producing 13."},
  {prompt:"Inventory is 12. Sell 3 items, then receive 2. What is the updated inventory?",options:["14","11","9"],answer:"11",reason:"12 − 3 = 9, then 9 + 2 = 11. Each event uses the latest state."}],
 "GL-001-007":[
  {prompt:"Start with 4. Subtract 1, then triple the result. What is the final value?",options:["11","9","12"],answer:"9",reason:"4 − 1 = 3, then 3 × 3 = 9. Reversing the operations would give 11."},
  {prompt:"Start at 5. Double, then add 2. What is the result?",options:["14","12","7"],answer:"12",reason:"5 × 2 = 10, then 10 + 2 = 12. The same operations in another order can differ."}],
 "GL-001-008":[
  {prompt:"Free delivery applies when total is at least ₹500. The total is exactly ₹500. Does it qualify?",options:["Yes","No"],answer:"Yes",reason:"At least means greater than or equal to; equality is included."},
  {prompt:"A contest accepts ages strictly greater than 18. A participant is 18. Which branch applies?",options:["Accept","Reject"],answer:"Reject",reason:"Strictly greater excludes equality. Test the boundary instead of guessing."}],
 "GL-001-009":[
  {prompt:"A machine stamps one label per parcel. There are zero parcels. How many stamps should it make?",options:["1","0","2"],answer:"0",reason:"The body should run only for an existing parcel. Empty input requires zero actions."},
  {prompt:"There are 6 tickets to validate. A faulty loop validates only the first 5. How many remain unchecked?",options:["0","1","5"],answer:"1",reason:"6 − 5 = 1. The stopping condition excluded the final item."}],
 "GL-001-010":[
  {prompt:"Expected route: east 2, north 1. Trace shows east 2 correctly, then south 1. Where is the first wrong instruction?",options:["First east movement","Last vertical movement","Initial position"],answer:"Last vertical movement",reason:"The horizontal state matches expectations. The first divergence occurs when the vertical direction changes incorrectly."},
  {prompt:"A sum program should add [2,3]. Trace: total starts 0, becomes 2, then becomes 3. What is the likely faulty update?",options:["Replacing total with current item","Starting total at zero","Adding item to previous total"],answer:"Replacing total with current item",reason:"The observed second state is 3 instead of 5; replacing rather than accumulating explains this trace. Other code evidence is needed to establish the exact bug."}]
};
export function transferTask(id:string,attempt:number):TransferTask {
 const items=TRANSFER_TASKS[id];
 if(!items||!Number.isInteger(attempt)||attempt<0||attempt>=items.length) throw new Error("Unknown formative transfer task");
 return items[attempt];
}
