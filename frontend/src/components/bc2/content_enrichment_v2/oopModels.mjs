// Bounded Java teaching projections, not execution traces or official grading.
function integer(value,min,max) {
  if (!["string","number"].includes(typeof value) || String(value).trim()==="" || !Number.isSafeInteger(Number(value)) || Number(value)<min || Number(value)>max)
    throw Error(`Use a whole number from ${min} to ${max}.`);
  return Number(value);
}
function choice(value,allowed) {
  const selected=String(value).trim().toLowerCase();
  if(!allowed.includes(selected))throw Error(`Choose ${allowed.join(" or ")}.`);
  return selected;
}
const cell=(label,value)=>({label,value:String(value)});
function frame(source,line,title,detail,cells) {
  const index=source.split("\n").findIndex(value=>value.trim()===line);
  if(index<0)throw Error("Teaching source line missing.");
  return {title,detail,cells,source_line:index+1};
}
function objectMutation(input,receiverMode) {
  const a=integer(input.a,0,1000),b=integer(input.b,0,1000),amount=integer(input.amount,0,1000);
  const receiver=receiverMode?choice(input.receiver,["a","b"]):"a";
  const source=[
    "public class Main {",
    "  static class Account {",
    "    int balance;",
    "    Account(int value) { balance = value; }",
    "    void deposit(int amount) { balance += amount; }",
    "  }",
    "  public static void main(String[] args) {",
    `    Account a = new Account(${a});`,
    `    Account b = new Account(${b});`,
    `    Account target = ${receiver};`,
    `    target.deposit(${amount});`,
    '    System.out.println(a.balance + "," + b.balance);',
    "  }",
    "}",
  ].join("\n");
  const state={a,b};let bound=false;
  const cells=()=>[cell("Object A · balance",state.a),cell("Object B · balance",state.b),cell("target refers to",bound?receiver.toUpperCase():"not declared yet")];
  const diagram=()=>({kind:"network",directed:true,nodes:[
    {id:"a",label:"A",x:100,y:145,status:bound&&receiver==="a"?"active":"idle"},
    {id:"b",label:"B",x:260,y:145,status:bound&&receiver==="b"?"active":"idle"},
    ...(bound?[{id:"target",label:"T",x:180,y:45,status:"active"}]:[]),
  ],edges:bound?[{from:"target",to:receiver}]:[]});
  const frames=[frame(source,`Account b = new Account(${b});`,"Construct distinct accounts","Each new expression constructs a separate object. A and B are symbolic identities, not memory addresses.",cells())];
  frames[0].visual=diagram();
  bound=true;
  frames.push({...frame(source,`Account target = ${receiver};`,"Bind the receiver reference",`T represents target. Its arrow refers to object ${receiver.toUpperCase()}; assigning a reference does not copy the object.`,cells()),visual:diagram()});
  state[receiver]+=amount;
  frames.push({...frame(source,`target.deposit(${amount});`,"Invoke the instance method",`Inside deposit, this is object ${receiver.toUpperCase()}. Only that object's balance changes.`,cells()),visual:diagram()});
  const result=`${state.a},${state.b}`;
  frames.push({...frame(source,'System.out.println(a.balance + "," + b.balance);',"Read both objects","The order of the printed values is A, then B.",cells()),visual:diagram()});
  return {frames,result,source};
}
function classCounter(input) {
  const count=integer(input.count,0,8),drop=integer(input.drop,0,count);
  const source=["public class Main {","  static class Account {","    static int created = 0;","    Account() { created++; }","  }","  public static void main(String[] args) {",
    `    Account[] accounts = new Account[${count}];`,`    for (int i = 0; i < ${count}; i++) accounts[i] = new Account();`,
    `    for (int i = 0; i < ${drop}; i++) accounts[i] = null;`,"    System.out.println(Account.created);","  }","}"].join("\n");
  let created=0;
  const references=Array(count).fill("null");
  const cells=()=>[cell("Account.created · class field",created),cell("Array references",references.map((v,i)=>`${i} → ${v}`).join("; ")||"empty")];
  const frames=[frame(source,`Account[] accounts = new Account[${count}];`,"Allocate the reference array","Allocating the array does not construct Account instances. The class counter starts at zero.",cells())];
  for(let i=0;i<count;i++){
    references[i]=`object ${i+1}`;created++;
    frames.push(frame(source,`for (int i = 0; i < ${count}; i++) accounts[i] = new Account();`,`Construct account ${i+1}`,"Every constructor increments the same class field once.",cells()));
  }
  for(let i=0;i<drop;i++){
    references[i]="null";
    frames.push(frame(source,`for (int i = 0; i < ${drop}; i++) accounts[i] = null;`,`Clear array reference ${i}`,"This assignment does not decrement created. A count of constructions is not a count of live objects, and this model makes no garbage-collection claim.",cells()));
  }
  frames.push(frame(source,"System.out.println(Account.created);","Read class-wide state","Read the shared field through its class name.",cells()));
  return {frames,result:created,source};
}
function withdrawal(input) {
  let balance=integer(input.balance,0,1000);
  const amount=integer(input.amount,-1000,1000),mode=choice(input.mode,["guarded","direct"]),initial=balance;
  const source=["public class Main {","  static class Account {",`    ${mode==="guarded"?"private":"public"} int balance;`,"    Account(int value) { balance = value; }",
    "    boolean withdraw(int amount) {","      if (amount < 0 || amount > balance) return false;","      balance -= amount;","      return true;","    }","    public int getBalance() { return balance; }","  }","  public static void main(String[] args) {",`    Account a = new Account(${initial});`,
    mode==="guarded"?`    a.withdraw(${amount});`:`    a.balance -= ${amount};`,"    System.out.println(a.getBalance());","  }","}"].join("\n");
  const cells=()=>[cell("Account balance",balance),cell("Requested amount",amount),cell("Nonnegative balance invariant",balance>=0?"holds":"broken")];
  const frames=[frame(source,`Account a = new Account(${initial});`,"Construct a valid account","The initial balance is nonnegative.",cells())];
  const allowed=mode==="direct"||(amount>=0&&amount<=balance);
  if(mode==="guarded")frames.push(frame(source,"if (amount < 0 || amount > balance) return false;","Check before mutation",allowed?"The requested amount is nonnegative and available.":"Reject the request before changing balance.",cells()));
  if(allowed)balance-=amount;
  frames.push(frame(source,mode==="guarded"?`a.withdraw(${amount});`:`a.balance -= ${amount};`,allowed?"Apply the operation":"Preserve the original state",mode==="direct"?"Direct access bypasses the withdrawal rule. Try an excessive or negative amount.":allowed?"The method applies the validated withdrawal.":"A rejected withdrawal leaves the balance unchanged.",cells()));
  return {frames,result:balance,source};
}
function accessBoundary(input) {
  const visibility=choice(input.visibility,["public","private"]),balance=integer(input.balance,0,1000);
  // Java source-file launch executes the first top-level class. Keep Main
  // first while preserving Account as a separate top-level class.
  const source=["public class Main {","  public static void main(String[] args) {","    Account a = new Account();","    System.out.println(a.getBalance());","  }","}","class Account {",`  private int balance = ${balance};`,`  ${visibility} int getBalance() { return balance; }`,"}"].join("\n");
  const allowed=visibility==="public";
  const frames=[frame(source,`${visibility} int getBalance() { return balance; }`,"Declare the access boundary","These are separate top-level classes in the same unnamed package. The getter's modifier controls this client call.",[cell("Getter visibility",visibility),cell("Balance field","private")]),
    frame(source,"System.out.println(a.getBalance());","Check the external caller",allowed?"The public getter can be called here. Its body can read its own class's private field.":"Main cannot invoke this private getter. This source would be rejected at compile time, before printing.",[cell("Caller","Main"),cell("Modeled access decision",allowed?"allowed":"blocked"),cell("Modeled output",allowed?balance:"no execution")])];
  return {frames,result:allowed?"allowed":"blocked",source};
}
function javaMemberAccess(input) {
  const modifier=choice(input.modifier,["private","protected","package","public"]);
  const context=choice(input.context,["declaring class","same package","outside subclass","outside unrelated"]);
  // The cross-package subclass case models access through an inherited member
  // on the subclass receiver; other receiver expressions have extra restrictions.
  const allowed=context==="declaring class" || modifier==="public" ||
    (context==="same package" && modifier!=="private") ||
    (context==="outside subclass" && modifier==="protected");
  const frames=[
    {title:"Declare the member",detail:modifier==="package"?"An omitted modifier gives package-private access.":"The modifier controls this member's Java access.",cells:[cell("Modifier",modifier),cell("Caller",context)]},
    {title:"Check the caller",detail:context==="outside subclass"?"This case accesses the inherited member through the subclass receiver. Java restricts other cross-package receiver expressions.":"This is a compile-time access check; private is not a security sandbox.",cells:[cell("Decision",allowed?"allowed":"blocked")]}
  ];
  return {frames,result:allowed?"allowed":"blocked"};
}
function getterExposure(input) {
  const mode=choice(input.mode,["value","copy","alias"]);
  const initial=integer(input.initial,0,1000),change=integer(input.change,0,1000);
  const internal=mode==="alias"?initial+change:initial;
  const frames=[
    {title:"Read the value",detail:mode==="value"?"The getter returns a primitive number. There is no public setter.":"A getter returns a list; compare a new list with the internal list reference.",cells:[cell("Internal",initial),cell("Getter mode",mode)]},
    {title:"Change the caller's result",detail:mode==="alias"?"The caller holds the internal list reference, so adding items changes the object.":mode==="copy"?"The caller changes a separate list; the internal list remains unchanged. A shallow copy does not copy mutable elements.":"Changing the caller's numeric variable does not mutate the account.",cells:[cell("Caller value or size",initial+change),cell("Internal value or size",internal)]}
  ];
  return {frames,result:internal};
}
function orderCancel(input) {
  const status=choice(input.status,["open","shipped","cancelled"]);
  const requested=integer(input.time,1,1000000);
  const previous=status==="cancelled"?integer(input.previousTime,1,1000000):null;
  // Illustrative policy: only open orders can be cancelled.
  const accepted=status==="open";
  const nextStatus=accepted?"cancelled":status;
  const cancelledAt=accepted?requested:previous;
  return {frames:[
    {title:"Inspect the order",detail:"This example policy allows cancellation only while an order is open. A cancelled order already has a cancellation time.",cells:[cell("Status",status),cell("Cancellation time",previous??"none")]},
    {title:"Validate cancellation",detail:accepted?"The order is open, so the domain operation accepts the request.":"The operation rejects the request and leaves both fields unchanged.",cells:[cell("Decision",accepted?"accepted":"rejected")]},
    {title:"Apply the transition",detail:"The model updates status and cancellation time as one in-memory operation. It does not model database transactions or concurrency.",cells:[cell("Status",nextStatus),cell("Cancellation time",cancelledAt??"none")]}
  ],result:nextStatus+","+(cancelledAt??"none")};
}
function teachingStep(title,detail,values) {
  return {title,detail,cells:Object.entries(values).map(([label,value])=>cell(label,value))};
}
function pointConstruction(input) {
  const form=choice(input.form,["default","coordinates"]);
  const x=integer(input.x,-1000,1000),y=integer(input.y,-1000,1000);
  const px=form==="default"?0:x,py=form==="default"?0:y;
  return {frames:[
    teachingStep("Select the constructor","Java resolves the constructor by its argument list.",{"Call":form==="default"?"new Point()":`new Point(${x}, ${y})`}),
    teachingStep("Initialize through one path",form==="default"?"Point() delegates to this(0, 0). The two-argument constructor owns field initialization.":"Point(int x, int y) initializes both fields directly.",{"Constructor":`Point(${px}, ${py})`}),
    teachingStep("Inspect the new object","Both creation forms initialize a Point with independent instance fields.",{x:px,y:py})
  ],result:`${px},${py}`};
}
function namedMoneyFactory(input) {
  const rupees=integer(input.rupees,-100000,100000);
  const accepted=rupees>=0;
  return {frames:[
    teachingStep("Call the named factory","Money.ofRupees documents the unit. This example Money type accepts only nonnegative amounts.",{rupees}),
    teachingStep("Validate before creation",accepted?"Convert whole rupees into paise and create the value.":"Reject a negative amount before construction.",{"Result":accepted?`${rupees*100} paise`:"rejected"})
  ],result:accepted?rupees*100:"rejected"};
}
function requestBuilder(input) {
  const url=String(input.url??"").trim(),timeout=integer(input.timeout,0,60000);
  const header=String(input.header??"").trim();
  if(url.length>200||header.length>80)throw Error("Keep URL under 200 and header under 80 characters.");
  const valid=/^https?:\/\/[^\s/]+(?:\/[^\s]*)?$/.test(url)&&timeout>0;
  return {frames:[
    teachingStep("Collect configuration","Builder calls stage the values without making a network request.",{"URL":url||"missing","Timeout ms":timeout,"Header":header||"none"}),
    teachingStep("Validate at build()",valid?"The example builder requires an HTTP(S) URL and a positive timeout.":"The example builder rejects a missing or invalid HTTP(S) URL or zero timeout.",{"Result":valid?"built":"rejected"}),
    teachingStep("Inspect the result","A successful build snapshots configuration; no request has been sent.",{"Request":valid?"created":"not created"})
  ],result:valid?"built":"rejected"};
}
function abstractShape(input) {
  const kind=choice(input.kind,["shape","circle"]),radius=integer(input.radius,1,100);
  const allowed=kind==="circle";
  return {frames:[
    teachingStep("Inspect abstract Shape","Shape declares abstract area() and implements name().",{Class:"Shape",name:"Shape",area:"abstract"}),
    teachingStep("Select construction",allowed?"Circle supplies area(), so it can be constructed.":"Java cannot instantiate abstract Shape directly.",{Call:`new ${allowed?"Circle":"Shape"}()`,Result:allowed?"constructed":"blocked"}),
    teachingStep("Invoke behavior",allowed?"Circle inherits name() and provides its own area. Area is represented as a multiple of π.":"No instance exists after the compile-time rejection.",{name:allowed?"Shape":"none","Area / π":allowed?radius*radius:"none"})
  ],result:allowed?radius*radius:"blocked"};
}
function printableContract(input) {
  const kind=choice(input.kind,["invoice","ticket","missing"]);
  const output=kind==="invoice"?"Invoice":kind==="ticket"?"Ticket":"blocked";
  return {frames:[
    teachingStep("Read the interface","Printable declares print(); it does not prescribe instance storage.",{Contract:"void print()"}),
    teachingStep("Select implementation",kind==="missing"?"A concrete class without the required method cannot implement this contract.":"Each concrete implementation supplies print().",{Class:kind,Method:kind==="missing"?"missing":"print()"}),
    teachingStep("Call through Printable","An implementing object supplies its own print behavior.",{Output:output})
  ],result:output};
}
function javaFinalRule(input) {
  const target=choice(input.target,["class","method"]),final=choice(input.final,["yes","no"])==="yes";
  const action=target==="class"?choice(input.action,["extend","mutate"]):choice(input.action,["override","overload"]);
  const blocked=final&&["extend","override"].includes(action);
  return {frames:[
    teachingStep("Declare the Java restriction","Final on a class prevents further inheritance; final on an instance method prevents overriding.",{Target:target,Final:final?"yes":"no"}),
    teachingStep("Check the proposed operation",action==="mutate"?"Final classes may contain mutable fields; this example field is not final.":action==="overload"?"A distinct parameter signature is a separate overload.":blocked?"The declaration would be rejected at compile time.":"The example has no other restriction on this operation.",{Action:action,Decision:blocked?"blocked":"allowed"})
  ],result:blocked?"blocked":"allowed"};
}
function javaBinding(input) {
  const mode=choice(input.mode,["overload","override","static"]);
  const declared=choice(input.declared,["base","derived"]),actual=choice(input.actual,["base","derived"]);
  if(declared==="derived"&&actual==="base")throw Error("A base object cannot be assigned to a derived reference without a compatible cast.");
  const selected=mode==="override"?actual:declared;
  return {frames:[
    teachingStep("Bind the reference","The declared type and actual object's type can differ.",{"Declared type":declared,"Runtime object":actual}),
    teachingStep("Select the implementation",mode==="overload"?"For these two accessible overloads, compile-time argument type selects f(Base) or f(Derived).":mode==="static"?"A Java static method is hidden, not dynamically overridden; selection uses the declared reference type.":"An overridable instance method uses the runtime receiver.",{Mode:mode,Selected:selected})
  ],result:selected};
}
function superValidation(input) {
  const balance=integer(input.balance,0,1000),amount=integer(input.amount,-1000,1000),limit=integer(input.limit,0,1000);
  const base=amount>=0&&amount<=balance,derived=base&&amount<=limit;
  return {frames:[
    teachingStep("Invoke super.validate()","The subclass explicitly calls the base implementation to preserve the balance rule.",{Balance:balance,Amount:amount,"Base accepts":base?"yes":"no"}),
    teachingStep("Apply the subclass rule",base?"The subclass additionally enforces its own transaction limit.":"The base rejection prevents the operation.",{Limit:limit,Decision:derived?"accepted":"rejected"})
  ],result:derived?"accepted":"rejected"};
}
function shapeReference(input) {
  const mode=choice(input.mode,["upcast","downcast"]),actual=choice(input.actual,["circle","square"]);
  const target=mode==="upcast"?"shape":choice(input.target,["circle","square"]);
  const allowed=mode==="upcast"||actual===target;
  return {frames:[
    teachingStep("Inspect the original object","A reference assignment or cast does not construct a new shape.",{"Actual object":actual,"Reference before":mode==="upcast"?actual:"shape"}),
    teachingStep("Check reference conversion",mode==="upcast"?"The subtype can be assigned to a Shape reference.":allowed?"Runtime object is compatible with the narrower type.":"A direct incompatible downcast throws ClassCastException; an instanceof guard could avoid it.",{"Target reference":target,Outcome:allowed?"allowed":"blocked"}),
    teachingStep("Inspect object identity","The actual object is unchanged.",{"Actual object":actual,"Reference after":allowed?target:"none"})
  ],result:allowed?(mode==="upcast"?actual:"allowed"):"blocked"};
}
function covariantReturn(input) {
  const type=choice(input.type,["shape","circle","unrelated"]);
  const allowed=type!=="unrelated";
  return {frames:[
    teachingStep("Read the base method","Shape copy() promises a reference compatible with Shape.",{"Base return":"Shape"}),
    teachingStep("Check the override",allowed?"The override can retain Shape or narrow its return to a subtype Circle.":"An unrelated reference return type is incompatible with this override.",{"Override return":type,Decision:allowed?"allowed":"blocked"})
  ],result:allowed?"allowed":"blocked"};
}
function shapeCollection(input) {
  const sides=String(input.sides??"").trim().split(",");
  if(sides.length<1||sides.length>12)throw Error("Use 1–12 shape:value entries.");
  let squareArea=0,circleCoefficient=0;const frames=[teachingStep("Read the common Shape contract","Circle and Square implement area(). Keep π symbolic to avoid rounding.",{Contract:"area()"})];
  for(const entry of sides){
    const [kind,a,...rest]=entry.trim().split(":");
    if(rest.length||!["square","circle"].includes(kind))throw Error("Use square:side or circle:radius.");
    const x=integer(a,1,100),area=x*x;
    if(kind==="circle")circleCoefficient+=area;else squareArea+=area;
    frames.push(teachingStep("Dispatch area()","The common reference invokes this object’s implementation.",{Shape:kind,Area:kind==="circle"?area+"π":area,"Square area total":squareArea,"π coefficient total":circleCoefficient}));
  }
  return {frames,result:squareArea+","+circleCoefficient};
}
function responsibilitySplit(input) {
  const design=choice(input.design,["combined","split"]),change=choice(input.change,["calculation","format"]);
  const affected=design==="combined"?"InvoiceService":change==="calculation"?"InvoiceCalculator":"InvoiceFormatter";
  return {frames:[
    teachingStep("Identify responsibilities","Calculation determines totals; formatting determines presentation.",{Design:design,Change:change}),
    teachingStep("Locate the change","In this example the split isolates each reason to change.",{Component:affected})
  ],result:affected};
}
function discountPolicy(input) {
  const subtotal=integer(input.subtotal,0,100000),policy=choice(input.policy,["none","tenpercent","fixed"]);
  const discount=policy==="none"?0:policy==="fixed"?Math.min(50,subtotal):Math.floor(subtotal/10);
  return {frames:[
    teachingStep("Choose a discount implementation","Each policy implements the same discount contract; add a policy without editing checkout calculation.",{Policy:policy,Subtotal:subtotal}),
    teachingStep("Apply the policy","The no-discount, ten-percent (rounded down), and fixed-50 policies produce bounded discounts.",{Discount:discount,Total:subtotal-discount})
  ],result:subtotal-discount};
}
function accountSubstitution(input) {
  const type=choice(input.type,["writable","readonly"]),balance=integer(input.balance,0,1000),amount=integer(input.amount,1,1000);
  const actual=type==="writable"?balance+amount:balance;
  return {frames:[
    teachingStep("Read the base contract","A valid positive deposit promises to increase the balance by that amount.",{Balance:balance,Deposit:amount,Expected:balance+amount}),
    teachingStep("Check substituted behavior",type==="readonly"?"This read-only implementation refuses the deposit and violates the writable contract.":"The writable implementation fulfills the deposit promise.",{Type:type,Actual:actual,Contract:actual===balance+amount?"holds":"violated"})
  ],result:actual===balance+amount?"holds":"violated"};
}
function deviceContract(input) {
  const device=choice(input.device,["printer","multifunction"]),contract=choice(input.contract,["print","print-and-scan"]);
  const fits=contract==="print"||device==="multifunction";
  return {frames:[
    teachingStep("Inspect supported operations","A printer supports print; a multifunction device also supports scan.",{Device:device,Operations:device==="printer"?"print":"print, scan"}),
    teachingStep("Compare required interface",fits?"The device can fulfill all required methods.":"The combined interface requires an unrelated scan method from a print-only device.",{Contract:contract,Decision:fits?"fits":"mismatch"})
  ],result:fits?"fits":"mismatch"};
}
function paymentGateway(input) {
  const provider=choice(input.provider,["card","wallet","legacy"]),amount=integer(input.amount,1,10000),available=choice(input.available,["yes","no"])==="yes";
  const inspect=choice(input.inspect??"outcome",["outcome","argument"]);
  return {frames:[
    teachingStep("Call the payment contract","Checkout passes amount in whole rupees to PaymentGateway. Provider selection is outside checkout.",{Provider:provider,Rupees:amount}),
    teachingStep("Translate at the boundary",provider==="legacy"?"This example adapter converts rupees to paise for the legacy API.":"The example provider accepts whole rupees.",{"Provider argument":provider==="legacy"?amount*100:amount,Unit:provider==="legacy"?"paise":"rupees"}),
    teachingStep("Return a modeled outcome","Only the injected example gateway's availability determines this result; no payment is sent.",{Outcome:available?"accepted":"declined"})
   ],result:inspect==="argument"?(provider==="legacy"?amount*100:amount):(available?"accepted":"declined")};
}
function repositoryInjection(input) {
  const repository=choice(input.repository,["real","fake"]),found=choice(input.found,["yes","no"])==="yes";
  return {frames:[
    teachingStep("Construct the service","The service receives a Repository interface in its constructor.",{Injected:repository}),
    teachingStep("Look up a record","A test can supply a fake with a controlled result; this model sends no database request.",{Result:found?"found":"missing"})
  ],result:found?"found":"missing"};
}
function shippingStrategy(input) {
  const strategy=choice(input.strategy,["road","air"]),weight=integer(input.weight,1,100);
  const rate=strategy==="road"?5:12,base=strategy==="road"?20:50,fee=base+rate*weight;
  return {frames:[
    teachingStep("Select a shipping strategy","The example shipping calculator depends on a pricing contract.",{Strategy:strategy,Weight:weight}),
    teachingStep("Evaluate selected pricing","Illustrative pricing is base + rate × weight.",{Base:base,Rate:rate,Fee:fee})
  ],result:fee};
}
function observerNotify(input) {
  const count=integer(input.count,0,12),unsubscribe=integer(input.unsubscribe,0,count),change=choice(input.change,["yes","no"]);
  const notifications=change==="yes"?count-unsubscribe:0;
  return {frames:[
    teachingStep("Register observers","Each remaining registration receives one notification when the model changes in this example.",{Registered:count,Removed:unsubscribe,Remaining:count-unsubscribe}),
    teachingStep("Publish the state change","No notification is emitted when no state change occurs.",{Changed:change,Notifications:notifications})
  ],result:notifications};
}
function streamDecorator(input) {
  const count=integer(input.count,0,12),logging=choice(input.logging,["yes","no"])==="yes";
  return {frames:[
    teachingStep("Compose the stream","A logging wrapper implements the same stream contract and delegates writes.",{Wrapper:logging?"logging":"none",Writes:count}),
    teachingStep("Forward calls","Each write reaches the base stream once; the logging wrapper adds one log entry per write.",{"Base writes":count,"Log entries":logging?count:0})
  ],result:logging?count:0};
}
function imageProxy(input) {
  const displays=integer(input.displays,0,12);
  return {frames:[
    teachingStep("Create the stand-in","The proxy exists without loading the image.",{Loads:0}),
    teachingStep("Request display","This lazy proxy loads on the first display and caches the image for subsequent displays.",{Displays:displays,Loads:displays>0?1:0})
  ],result:displays>0?1:0};
}
function deploymentFacade(input) {
  const build=choice(input.build,["pass","fail"]),test=choice(input.test,["pass","fail"]);
  const stages=build==="fail"?["build"]:test==="fail"?["build","test"]:["build","test","publish"];
  return {frames:stages.map(stage=>teachingStep("Coordinate "+stage,"The example facade stops on a failed prerequisite; no real build or deployment is executed.",{Stage:stage,Result:stage==="build"?build:stage==="test"?test:"modeled"})),result:stages.join(",")};
}
export const oopModels={responsibilitySplit,discountPolicy,accountSubstitution,deviceContract,paymentGateway,repositoryInjection,shippingStrategy,observerNotify,streamDecorator,imageProxy,deploymentFacade,abstractShape,printableContract,javaFinalRule,javaBinding,superValidation,shapeReference,covariantReturn,shapeCollection,pointConstruction,namedMoneyFactory,requestBuilder,orderCancel,getterExposure,javaMemberAccess,objectBalances:input=>objectMutation(input,false),instanceReceiver:input=>objectMutation(input,true),classCounter,guardedWithdrawal:withdrawal,javaAccessBoundary:accessBoundary};
