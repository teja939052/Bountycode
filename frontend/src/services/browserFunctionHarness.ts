// Explicit, public sample-only function contract. Never infer signatures from prose.
export type ValueType = "int" | "bool" | "int[]";
export interface FunctionContract {
  name: string;
  parameters: ValueType[];
  returns: ValueType;
  receiver?: "free" | "solution" | "static";
}
type Language = "c" | "cpp" | "java" | "python";
const types = new Set(["int", "bool", "int[]"]);
const identifier = /^[A-Za-z_][A-Za-z0-9_]{0,63}$/;
export function parseFunctionContract(raw: unknown): FunctionContract | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as Record<string, unknown>;
  if (typeof r.name !== "string" || !identifier.test(r.name) || r.name === "main" ||
      !Array.isArray(r.parameters) || r.parameters.length > 12 ||
      !r.parameters.every(t => typeof t === "string" && types.has(t)) ||
      typeof r.returns !== "string" || !types.has(r.returns) ||
      (r.receiver !== undefined && (typeof r.receiver !== "string" || !["free","solution","static"].includes(r.receiver)))) return null;
  return {name:r.name, parameters:r.parameters as ValueType[], returns:r.returns as ValueType,
    receiver:r.receiver as FunctionContract["receiver"]};
}
export function supportsFunctionContract(language: string, contract: FunctionContract): boolean {
  const receiver = contract.receiver ?? (language === "java" ? "solution" : "free");
  if (language === "c") return receiver === "free" && contract.returns !== "int[]";
  if (language === "cpp") return receiver === "free" || receiver === "solution" || receiver === "static";
  if (language === "java") return receiver === "solution" || receiver === "static";
  return language === "python" && receiver === "free";
}
const int = (v: unknown): v is number => typeof v === "number" && Number.isInteger(v) && v >= -2147483648 && v <= 2147483647;
function valid(type: ValueType, value: unknown): boolean {
  if (type === "int") return int(value);
  if (type === "bool") return typeof value === "boolean";
  return Array.isArray(value) && value.length <= 10000 && value.every(int);
}
export function parseArguments(input: string, contract: FunctionContract): unknown[] {
  if (input.length > 50000) throw new Error("Sample input is too large.");
  let args: unknown;
  try { args = JSON.parse(input); } catch { throw new Error("Function samples require an explicit JSON argument array."); }
  if (!Array.isArray(args) || args.length !== contract.parameters.length ||
      !contract.parameters.every((t,i) => valid(t,args[i]))) throw new Error("Sample arguments do not match the function signature.");
  return args;
}
function scalar(value: unknown, lang: Language): string {
  if (typeof value === "boolean") return lang === "c" ? (value ? "1" : "0") : String(value);
  return value === -2147483648 ? "(-2147483647-1)" : String(value);
}
export function buildFunctionProgram(language: Language, code: string, contract: FunctionContract, input: string): {code:string;stdin:string} {
  const checked = parseFunctionContract(contract);
  if (!checked || !supportsFunctionContract(language,checked)) throw new Error("This function signature is not supported by the browser harness.");
  const args = parseArguments(input,checked);
  const receiver = checked.receiver ?? (language === "java" ? "solution" : "free");
  if (language === "python") return {code:code + "\n\nimport json as __bf_json\nimport sys as __bf_sys\nprint(__bf_json.dumps(" + checked.name + "(*__bf_json.loads(__bf_sys.stdin.read())), separators=(',', ':')))\n",stdin:JSON.stringify(args)};
  // Java class bytes can be reused across samples only when generated source
  // is independent of the input. Use a bounded line protocol, not Java literals.
  if (language === "java") {
    const java=code.replace(/\bpublic\s+class\s+Solution\b/,"class Solution");
    if(/\bpackage\s+|\bclass\s+Main\b/.test(java)) throw new Error("Java function practice requires a Solution class without a package.");
    const lines:string[]=[], declarations:string[]=[], calls:string[]=[];
    checked.parameters.forEach((type,i)=>{
      const name="__bf_arg_"+i, value=args[i];
      if(type==="int[]"){
        const array=value as number[];
        lines.push(String(array.length),...array.map(String));
        declarations.push("int[] "+name+"=new int[__bf_int(__bf_in)];",
          "for(int __bf_i=0;__bf_i<"+name+".length;__bf_i++) "+name+"[__bf_i]=__bf_int(__bf_in);");
      } else {
        lines.push(String(value));
        declarations.push(type==="int"?"int "+name+"=__bf_int(__bf_in);":
          "boolean "+name+"=java.lang.Boolean.parseBoolean(__bf_in.readLine());");
      }
      calls.push(name);
    });
    const stdin=lines.length?lines.join("\n")+"\n":"";
    if(stdin.length>50000) throw new Error("Encoded sample input is too large.");
    const invoke=(receiver==="static"?"Solution.":"new Solution().")+checked.name+"("+calls.join(",")+")";
    const print=checked.returns==="int[]"?
      "System.out.println(java.util.Arrays.toString("+invoke+"));":"System.out.println("+invoke+");";
    return {code:java+"\npublic class Main{\n"+
      "private static int __bf_int(java.io.BufferedReader in) throws java.io.IOException {return java.lang.Integer.parseInt(in.readLine());}\n"+
      "public static void main(String[] args) throws java.io.IOException {\n"+
      "java.io.BufferedReader __bf_in=new java.io.BufferedReader(new java.io.InputStreamReader(System.in,java.nio.charset.StandardCharsets.UTF_8));\n"+
      declarations.join("\n")+"\n"+print+"\n}}\n",stdin};
  }
  const declarations:string[] = [], calls:string[] = [];
  args.forEach((v,i)=>{
    const t=checked.parameters[i], n="__bf_arg_"+i;
    if (t!=="int[]") {calls.push(scalar(v,language));return;}
    const a=v as number[], values=a.map(x=>scalar(x,language)).join(",");
    if(language==="c"){
      // Explicit C convention: each array expands to (int *data, int length).
      declarations.push("int "+n+"["+Math.max(1,a.length)+"]={"+(values||"0")+"};");
      calls.push(n,String(a.length));
    } else if(language==="cpp"){
      declarations.push("std::vector<int> "+n+"={"+values+"};");
      calls.push(n);
    }
  });
  const pre=declarations.join("\n");
  let invoke=checked.name+"("+calls.join(",")+")";
  if (language==="c") {
    const format=checked.returns==="bool"?'printf("%s\\n", ('+invoke+')?"true":"false");':'printf("%d\\n",(int)('+invoke+'));';
    return {code:"#include <stdio.h>\n#include <stdbool.h>\n"+code+"\nint main(void){\n"+pre+"\n"+format+"\nreturn 0;}\n",stdin:""};
  }
  if (language==="cpp") {
    if(receiver==="solution") invoke="Solution()."+invoke;
    if(receiver==="static") invoke="Solution::"+invoke;
    const print=checked.returns==="int[]"?
      'auto __bf_r='+invoke+';std::cout<<"[";for(size_t i=0;i<__bf_r.size();++i){if(i)std::cout<<",";std::cout<<__bf_r[i];}std::cout<<"]\\n";':
      'std::cout<<std::boolalpha<<('+invoke+')<<"\\n";';
    return {code:"#include <iostream>\n#include <vector>\n"+code+"\nint main(){\n"+pre+"\n"+print+"\nreturn 0;}\n",stdin:""};
  }
  throw new Error("Unsupported browser harness language.");
}
export function functionOutputMatches(actual: string, expected: string, contract: FunctionContract): boolean {
  try {
    const a=JSON.parse(actual.trim()), e=JSON.parse(expected.trim());
    return valid(contract.returns,a) && valid(contract.returns,e) && JSON.stringify(a)===JSON.stringify(e);
  } catch { return false; }
}
