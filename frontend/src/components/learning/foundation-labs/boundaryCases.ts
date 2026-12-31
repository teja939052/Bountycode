import type {TeachingCase, TeachingTraceFrame} from "../TeachingCaseLab";

type BoundaryCase = TeachingCase & {trace: TeachingTraceFrame[]};
const frame = (line:number, title:string, explanation:string, state:Record<string,string|number>):TeachingTraceFrame =>
 ({line,title,explanation,state:Object.entries(state).map(([label,value])=>({label,value:String(value)}))});
const visible = (value:string) => JSON.stringify(value);

/** Explicitly bounded inputs: one decimal integer, a line separator, one label and a final separator. */
export function scannerCase(label:string, count:number, name:string, repair:boolean, separator="\n"):BoundaryCase {
 const stdin=count+separator+name+separator;
 const line=repair?6:5;
 const read=repair?name:"";
 const code=["import java.util.Scanner;","public class Main {","  public static void main(String[] args) {",
  "    Scanner in = new Scanner(System.in);",
  "    int count = in.nextInt();",
  ...(repair?["    in.nextLine(); // consume remainder of count line"]:[]),
  "    String label = in.nextLine();",
  '    System.out.println(count + ":[" + label + "]");',
  "  }","}"].join("\n");
 const trace=[
  frame(4,"Prepare input","The cursor is before the first character.",{Cursor:0,Unread:visible(stdin),count:"—",label:"—"}),
  frame(5,"Read integer token","nextInt consumes the integer, not the following line separator.",{Cursor:String(count).length,Unread:visible(stdin.slice(String(count).length)),count,label:"—"}),
  ...(repair?[frame(6,"Consume the count line","The extra nextLine returns the empty remainder and consumes the separator.",{Cursor:String(count).length+separator.length,Unread:visible(name+separator),count,label:"—"})]:[]),
  frame(line+1,"Read label",repair?"Read the entire next line, including any spaces.":"nextLine reads the empty remainder of the count line, not the label on the next line.",{Cursor:repair?stdin.length:String(count).length+separator.length,Unread:visible(repair?"":name+separator),count,label:visible(read)}),
  frame(line+2,"Print the result","Brackets make an empty label or surrounding spaces visible.",{count,label:visible(read),stdout:visible(count+":["+read+"]\n")})
 ];
 const cursorAt=(f:TeachingTraceFrame)=>f.state.find(c=>c.label==="Cursor")?.value;
 let cursor=0;
 for(const f of trace){const next=cursorAt(f);if(next!==undefined)cursor=Number(next);f.input={text:stdin,cursor};}
 return {label,code,stdin,illustrative_output:count+":["+read+"]\n",reasoning:repair?"Consume the first line's remainder before reading the label. A genuinely empty label is valid in this input format.":"The integer token leaves the line separator. The first nextLine consumes it and returns an empty string; the label remains unread.",trace,exactOutput:true};
}

/** A conceptual trace of this exact Java snippet, not an instrumented JVM trace. */
export function pairCase(label:string,n:number,broken:boolean):BoundaryCase {
 const stop=broken?n-1:n;
 const code=["public class Main {","  public static void main(String[] args) {","    int n = "+n+", count = 0;",
  "    for (int i = 0; i < n; i++) {",
  "      for (int j = i + 1; j < "+(broken?"n - 1":"n")+"; j++) {",
  "        count++;","      }","    }","    System.out.println(count);","  }","}"].join("\n");
 const visited:string[]=[];
 const missing:string[]=[];
 const trace:TeachingTraceFrame[]=[];
 const add=(f:TeachingTraceFrame,active?:string)=>trace.push({...f,pairs:{size:n,visited:[...visited],missing:[...missing],active}});
 add(frame(3,"Initialize","No pair has been visited.",{n,count:0,Visited:"—"}));
 for(let i=0;i<n;i++){
  add(frame(4,"Outer index "+i,"The inner index starts at i+1 for each new outer index.",{i,j:"—",count:visited.length,Visited:visited.join(" ")||"—"}));
  for(let j=i+1;j<stop;j++){
   add(frame(5,"Test inner bound",j+" < "+stop+" is true.",{i,j,count:visited.length,Visited:visited.join(" ")||"—"}),"("+i+","+j+")");
   visited.push("("+i+","+j+")");
   add(frame(6,"Visit "+visited[visited.length-1],"Each pair is distinct and has i < j.",{i,j,count:visited.length,Visited:visited.join(" ")}),visited[visited.length-1]);
  }
  const failed=Math.max(i+1,stop);
  if(broken&&i<n-1)missing.push("("+i+","+(n-1)+")");
  add(frame(5,"Stop inner loop",failed+" < "+stop+" is false. Advance the outer index.",{i,j:failed,count:visited.length,Visited:visited.join(" ")||"—",Missing:missing.join(" ")||"—"}));
 }
 add(frame(9,"Print count",broken?"The final index was excluded. Compare these missing pairs with the repaired bound.":"All distinct unordered pairs were visited exactly once.",{count:visited.length,Visited:visited.join(" ")||"—",Missing:missing.join(" ")||"—"}));
 return {label,code,illustrative_output:visited.length+"\n",reasoning:broken?"j < n - 1 excludes index n - 1. For n ≥ 2 that loses n - 1 pairs.":"j starts at i+1 and stops before n, so each distinct unordered pair appears once.",trace,exactOutput:true};
}

const scannerCases=[
 scannerCase("Read token then line",3,"Ada Rao",false),
 scannerCase("Repair: consume separator",3,"Ada Rao",true),
 scannerCase("Empty label",3,"",true),
 scannerCase("CRLF and spaces",12,"  Ada Rao  ",true,"\r\n")
];
const pairCases=[
 pairCase("Broken bound · n=4",4,true),
 pairCase("Repair · n=4",4,false),
 pairCase("One position",1,false),
 pairCase("Empty input",0,false),
 pairCase("Transfer · n=5",5,false)
];
export function boundaryCasesForLesson(slug:string):{title:string;cases:BoundaryCase[]}|undefined {
 switch(slug){
  case "java-l02-07":
  case "kinetic.java.application.07.v2":
   return {title:"Follow the Scanner cursor",cases:scannerCases};
  case "kinetic.beginner.loops.19.v1":
   return {title:"Find the missing final pair",cases:pairCases};
  default:return undefined;
 }
}
