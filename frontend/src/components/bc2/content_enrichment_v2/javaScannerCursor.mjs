// Source-bound language leaf for kinetic.java.application.07.v2 (Java 17).
// This is an authored logical consumption model, NOT a Scanner implementation,
// observed AST, physical buffer position or runtime trace. Only bounded input
// shapes below are supported. The generated Java is independently oracle-tested.
const sourceBefore = [
 "import java.util.Scanner;",
 "public class Main {",
 "    public static void main(String[] args) {",
 "        try (Scanner sc = new Scanner(System.in)) {",
 "            int age = sc.nextInt();",
];
const sourceAfter = ["        }", "    }", "}"];
const visible = value => JSON.stringify(value);
function snapshot(title,detail,line,stdin,cursor,age,returned,output,calls){
 return {title,detail,source_line:line,cells:[
  {label:"logical consumed offset",value:String(cursor)},
  {label:"age",value:age===null?"not assigned":String(age)},
  {label:"remaining input",value:visible(stdin.slice(cursor))},
  {label:"last line",value:returned===null?"not read":visible(returned)},
  {label:"captured output",value:visible(output)},
  {label:"modeled read calls",value:String(calls)},
 ],headers:["Consumed prefix","Unread suffix","Returned line"],
 rows:[[visible(stdin.slice(0,cursor)),visible(stdin.slice(cursor)),returned===null?"—":visible(returned)]]};
}

export function javaScannerCursor(input){
 const token=String(input.token??""),label=String(input.label??""),layout=String(input.layout),mode=String(input.mode),separator=String(input.separator);
 // Restrict to ASCII token syntax so Java locale/grouping/Unicode digits do
 // not silently become a JS approximation. Label contents themselves are data.
 if(!/^[A-Za-z0-9+-]{1,20}$/.test(token))throw Error("Enter a single bounded ASCII integer or malformed token (1–20 letters, digits, + or -).");
 if(label.length>64||/[\u0000-\u0008\u000a-\u001f\u007f\u0085\u2028\u2029]/.test(label))throw Error("Use a single label up to 64 characters, without line separators.");
 if(!["following","same","missing"].includes(layout))throw Error("Choose following, same or missing.");
 if(!["remainder","next"].includes(mode))throw Error("Choose remainder or next.");
 if(!["lf","crlf"].includes(separator))throw Error("Choose lf or crlf.");
 const newline=separator==="lf"?"\n":"\r\n";
 const stdin=layout==="missing"?token:layout==="same"?token+" "+label+newline:token+newline+label+newline;
 const lines=mode==="remainder"?[...sourceBefore,'            System.out.println("[" + sc.nextLine() + "]");',...sourceAfter]:
  [...sourceBefore,"            sc.nextLine(); // discard remainder of integer-only line","            String name = sc.nextLine();",'            System.out.println("[" + name + "]");',...sourceAfter];
 const source=lines.join("\n")+"\n";
 let cursor=0,age=null,returned=null,stdout="",calls=0;
 const frames=[snapshot("Input before the first read","The highlighted boundary describes the logical unread suffix, not the runtime Scanner's internal buffer.",5,stdin,cursor,age,returned,stdout,calls)];
 const add=(title,detail,line)=>frames.push(snapshot(title,detail,line,stdin,cursor,age,returned,stdout,calls));
 const finish=error=>({source,stdin,frames,result:error??stdout.slice(0,-1),stdout,error,modeledReadCalls:calls,
  provenance:"authored-conceptual"});
 calls++;
 // Scanner's default radix is ten; reject syntax outside this teaching subset.
 const candidate=/^[+-]?\d+$/.test(token)?Number(token):NaN;
 if(!Number.isSafeInteger(candidate)||candidate< -2147483648||candidate>2147483647){
  add("Integer token rejected","nextInt cannot consume this token as a signed Java int. The generated example throws InputMismatchException before any line read.",5);
  return finish("InputMismatchException");
 }
 age=candidate;cursor=token.length;
 add("Read the integer token","nextInt consumes the token, leaving any following separator or spaces unread.",5);
 function lineRead(line,discard){
  calls++;
  if(cursor===stdin.length){
   add("No line remains","nextLine throws NoSuchElementException when no line is available; this is not an intentionally empty label.",line);
   return false;
  }
  const rest=stdin.slice(cursor),breakIndex=rest.search(/[\r\n]/);
  const end=breakIndex<0?stdin.length:cursor+breakIndex;
  returned=stdin.slice(cursor,end);
  cursor=end;
  if(stdin.startsWith("\r\n",cursor))cursor+=2;
  else if(stdin[cursor]==="\r"||stdin[cursor]==="\n")cursor++;
  add(discard?"Consume the integer-line remainder":"Read the line remainder",
   discard?"This discard is appropriate only when the input contract places the label on the following line. It discards same-line text.":"nextLine returns the characters before the next separator (possibly empty or whitespace) and consumes the separator.",line);
  return true;
 }
 if(mode==="next"&&!lineRead(6,true))return finish("NoSuchElementException");
 const readLine=mode==="next"?7:6;
 if(!lineRead(readLine,false))return finish("NoSuchElementException");
 stdout="["+returned+"]\n";
 add("Print the bracketed label","Brackets make an empty return visible. This predicted output is from the bounded authored model; use the actual compiler to verify execution.",mode==="next"?8:6);
 return finish(null);
}
