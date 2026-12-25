// First tier for small, straight-line beginner programs. Compile the entire
// input to closed instructions before touching stdin. No eval, source-to-JS
// rewriting, host bindings, back edges or unbounded allocation. Any ambiguity
// (including runtime-dependent semantics) sends the original to the full tier.
const unsupported = Symbol("full runtime required");
function runtimeGuard(ok, line, reason) {
  if (!ok) throw { __quickRuntimeFailure: true, line: Number.isInteger(line) && line >= 1 ? line : 1, reason };
}
function need(ok) { if (!ok) throw unsupported; }
const id = /^[A-Za-z][A-Za-z0-9_]*$/;
const reserved = new Set(("int void public class static new return for while do if else switch case break continue " +
  "true false null main Main String System Scanner std printf scanf cout cin sort vector endl include using namespace " +
  "auto volatile signed unsigned char short long float double const enum struct union typedef extern register goto " +
  "default sizeof inline restrict throw throws try catch finally this super extends implements abstract package private " +
  "protected transient native final synchronized byte boolean import interface instanceof assert strictfp enum " +
  "alignas alignof and and_eq asm bitand bitor bool char8_t char16_t char32_t compl concept consteval constexpr " +
  "constinit const_cast co_await co_return co_yield decltype delete dynamic_cast explicit export friend mutable noexcept " +
  "not not_eq nullptr operator or or_eq reinterpret_cast requires static_assert static_cast template thread_local " +
  "typeid typename virtual wchar_t xor xor_eq input print sorted range len sum list in as async await def del elif " +
  "except from global is lambda nonlocal pass raise with yield False True None match type").split(" "));
const precedence = {"+":1, "-":1, "*":2, "/":2, "%":2};
const decimal = /^(?:0|[1-9][0-9]{0,9})$/;
function integer(n) {
  need(Number.isSafeInteger(n) && n >= -2147483648 && n <= 2147483647);
  return n;
}
function tokenize(source,python,lineOffset=0) {
  const scan = /[ \t]+|\n|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|"(?:[^"\\\n]|\\[nt"\\])*"|'(?:[^'\\\n]|\\[nt'\\])*'|<<|>>|::|[-+*/%=();.,<>{}&:[\]]/y;
  const tokens = [];
  const lines = [];
  let pos = 0, line = 1 + lineOffset, start = true;
  while (pos < source.length) {
    const token = scan.exec(source)?.[0];
    need(token && tokens.length < 1024);
    pos += token.length;
    if (token === "\n") {
      if (python && !start) { tokens.push("\n"); lines.push(line); }
      line++;
      start = true;
    } else if (/^[ \t]/.test(token)) {
      need(!python || !start);
    } else {
      tokens.push(token);
      lines.push(line);
      start = false;
    }
  }
  if (python && !start) { tokens.push("\n"); lines.push(line); }
  return {tokens,lines};
}

export function compileQuick(language,code) {
  need(["c","cpp","python","java"].includes(language));
  need(typeof code === "string" && code.length <= 8192 && !/[^\t\n\r -~]/.test(code));
  const py = language === "python", cpp = language === "cpp", java = language === "java";
  let source = code.replaceAll("\r\n","\n").trimEnd();
  let sourceLineOffset = 0;
  if (py) need(!source.includes("//") && !source.includes("**"));
  need(!source.includes("\r"));
  const includes = new Set();
  if (cpp || language === "c") {
    const allowed = cpp ? ["iostream","algorithm","vector"] : ["stdio.h"];
    let header;
    while ((header = /^[ \t\n]*#[ \t]*include[ \t]*<([a-z.]+)>[ \t]*\n/.exec(source))) {
      need(allowed.includes(header[1]));
      includes.add(header[1]);
      sourceLineOffset += (header[0].match(/\n/g) || []).length;
      source = source.slice(header[0].length);
    }
    need(includes.has(allowed[0]));
    // Token boundaries where C/C++ maximal munch would change the parse.
    need(!/(\+\+|--|\/\*|\/\/|<:|:>|<%|%>|%:|\?\?)/.test(source));
  }
  if (java) need(!/(\+\+|--|\/\*|\/\/)/.test(source));
  const tokenized = tokenize(source,py,sourceLineOffset), tokens = tokenized.tokens, tokenLines = tokenized.lines;
  const ops = [], symbols = new Map();
  let cursor = 0, scanner, imported = false;
  const peek = () => tokens[cursor];
  const pop = () => { need(cursor < tokens.length); return tokens[cursor++]; };
  const eat = t => { if (peek() !== t) return false; cursor++; return true; };
  const expect = (...ts) => { for (const t of ts) need(eat(t)); };
  const emit = (op,arg) => ops.push([op,arg,tokenLines[Math.max(0,cursor-1)] ?? 1]);
  const name = () => {
    const s = pop();
    need(id.test(s) && (!reserved.has(s) || (!py && s==="in")) && !s.includes("__") && s !== scanner);
    if (!py) need(!/^[A-Z_]+$/.test(s));
    return s;
  };
  const declare = (s,kind) => {
    need(py || !symbols.has(s));
    symbols.set(s,kind);
    emit("store",s);
  };
  function textLiteral() {
    const t = pop();
    need(t.startsWith('"') || (py && t.startsWith("'")));
    need(!t.includes("\t"));
    return t.slice(1,-1).replace(/\\(.)/g,(_,c)=> c==="n" ? "\n" : c==="t" ? "\t" : c);
  }
  function expr(min=1,depth=0) {
    need(depth < 32);
    if (eat("(")) {
      expr(1,depth+1); expect(")");
    } else if (eat("-")) {
      expr(3,depth+1); emit("neg");
    } else if (decimal.test(peek())) {
      emit("constant",integer(Number(pop())));
    } else if (py && eat("int")) {
      expect("(","input","(",")",")"); emit("read");
    } else if (java && scanner && eat(scanner)) {
      expect(".","nextInt","(",")"); emit("read");
    } else {
      const s = name();
      need(symbols.get(s)==="int"); emit("load",s);
    }
    while (Object.hasOwn(precedence,peek()) && precedence[peek()]>=min) {
      const op=pop();
      need(!py || op!=="/");
      expr(precedence[op]+1,depth+1); emit(op);
    }
  }
  function array(end) {
    let n=0;
    if (!eat(end)) {
      do { expr(); n++; } while (eat(","));
      expect(end);
    }
    emit("array",n);
  }
  function output() {
    if (peek()?.startsWith('"') || (py && peek()?.startsWith("'"))) emit("text",textLiteral());
    else if (py && symbols.get(peek())==="string") {
      emit("load",pop());
      if (eat(".")) { expect("upper","(",")"); emit("upper"); }
      emit("print");
    }
    else { expr(); emit("print"); }
  }
  function pythonStatement() {
    if (eat("print")) {
      expect("(");
      if (!eat(")")) {
        let first = true;
        do {
          if (!first) emit("text"," ");
          first = false;
          if (eat("sorted")) {
            expect("(");
            if (eat("[")) array("]");
            else {
              const s = name();
              need(symbols.get(s)==="array"); emit("load",s);
            }
            expect(")"); emit("sortedList");
          } else output();
        } while (eat(","));
        expect(")");
      }
      emit("text","\n");
    } else {
      const s = name(); expect("=");
      if (eat("[")) { array("]"); declare(s,"array"); }
      else if (eat("input")) {
        expect("(",")"); emit("line");
        if (eat(".")) { expect("strip","(",")"); emit("strip"); }
        declare(s,"string");
      }
      else { expr(); declare(s,"int"); }
    }
    expect("\n");
  }
  function cppStatement() {
    if (eat("for")) {
      expect("(","int"); const item = name(); expect(":");
      const s = name(); need(symbols.get(s)==="vector" && !symbols.has(item));
      symbols.set(item,"int");
      expect(")");
      const block=eat("{");
      expect("std","::","cout","<<",item);
      let separator="";
      if (eat("<<")) {
        if (eat("' '")) separator=" ";
        else if (eat("'\\n'")) separator="\n";
        else separator=textLiteral();
      }
      expect(";"); if (block) expect("}");
      emit("load",s); emit("printEach",{separator,item});
      return;
    }
    expect("std","::");
    if (eat("vector")) {
      need(includes.has("vector")); expect("<","int",">");
      const s=name(); eat("="); expect("{"); array("}");
      declare(s,"vector");
    } else if (eat("sort")) {
      need(includes.has("algorithm")); expect("("); const s=name();
      need(symbols.get(s)==="vector");
      expect(".","begin","(",")",",",s,".","end","(",")",")"); emit("sort",s);
    } else {
      expect("cout","<<");
      do {
        if (eat("'\\n'")) emit("text","\n");
        else if (eat("' '")) emit("text"," ");
        else if (eat("std")) { expect("::","endl"); emit("text","\n"); }
        else output();
      } while (eat("<<"));
    }
    expect(";");
  }
  function statement() {
    if (eat("int")) {
      const s=name();
      if (eat("=")) expr();
      else if (cpp) {
        expect(";","std","::","cin",">>",s); emit("read");
      } else {
        need(language==="c");
        expect(";","scanf","(",'"%d"',",","&",s,")"); emit("read");
      }
      expect(";"); declare(s,"int");
    } else if (cpp) cppStatement();
    else if (java) {
      if (eat("Scanner")) {
        need(imported && !scanner);
        const s=name(); need(!symbols.has(s));
        expect("=","new","Scanner","(","System",".","in",")",";"); scanner=s;
      } else {
        expect("System",".","out",".");
        const line = eat("println");
        if (!line) expect("print");
        expect("("); if (!line || peek()!==")") output();
        expect(")",";"); if (line) emit("text","\n");
      }
    } else {
      expect("printf","(");
      const format=textLiteral();
      const parts=format.split("%d");
      need(parts.every(part=>!part.includes("%")));
      for (const [i,part] of parts.entries()) {
        if (i) { expect(","); expr(); emit("print"); }
        emit("text",part);
      }
      expect(")",";");
    }
  }
  if (py) {
    while (cursor < tokens.length) pythonStatement();
  } else {
    if (java) {
      if (eat("import")) { expect("java",".","util","."); if (!eat("*")) expect("Scanner"); expect(";"); imported=true; }
      eat("public"); expect("class","Main","{","public","static","void","main","(","String","[","]");
      symbols.set(name(),"args"); expect(")","{");
    } else {
      expect("int","main","("); eat("void"); expect(")","{");
    }
    while (peek()!=="}" && peek()!=="return") statement();
    if (!java && eat("return")) expect("0",";");
    expect("}"); if (java) expect("}");
  }
  need(cursor === tokens.length && ops.length);
  return ops;
}

function execute(ops,language,stdin,trace=false) {
  runtimeGuard(typeof stdin==="string" && stdin.length<=50000, 1, "Input exceeds the practice limit.");
  const stack=[], vars=new Map();
  const input = language==="python" ? stdin.split("\n") : stdin.split(/[ \t\n\r]+/).filter(Boolean);
  let at=0, stdout="", truncated=false;
  const events=[];
  const emit=(kind,label,payload={},lineNumber)=>{
    if (!trace || truncated) return;
    if (events.length >= 256) { truncated=true; return; }
    events.push({id:`runtime-${events.length}`,kind,line:lineNumber,label,evidence:"runtime-trace",payload});
  };
  const summary=value=>Array.isArray(value)?`array(${value.length})`:typeof value === "string" ? value.slice(0,120) : value;
  const write = (s, line) => { runtimeGuard(stdout.length+s.length<=65536, line, "Program output exceeded the practice limit."); stdout+=s; };
  const ascending=(a,b)=>a-b;
  for (let opIndex=0; opIndex<ops.length; opIndex++) {
    const [op,arg,line]=ops[opIndex];
    emit("operation",`${op} instruction`,{op_index:opIndex},line);
    switch (op) {
      case "constant": stack.push(arg); break;
      case "line": {
        runtimeGuard(at<input.length-1 || (at===input.length-1 && input[at]!==""), line, "The program requested an input line that was not provided.");
        const inputLine=input[at++].replace(/\r$/,"");
        runtimeGuard(!/[^\t -~]/.test(inputLine), line, "Input contains characters outside the practice contract.");
        stack.push(inputLine); emit("memory-read","Read input line",{value:summary(inputLine)},line); break;
      }
      case "strip": stack.push(stack.pop().trim()); break;
      case "upper": stack.push(stack.pop().toUpperCase()); break;
      case "read": {
        const token=input[at++];
        runtimeGuard(token && /^[ \t]*[+-]?[0-9]{1,10}[ \t]*\r?$/.test(token), line, "Input does not match the integer contract.");
        stack.push(integer(Number(token))); emit("memory-read","Read integer input",{value:Number(token)},line); break;
      }
      case "load": stack.push(vars.get(arg)); emit("memory-read",`Read ${arg}`,{value:summary(vars.get(arg))},line); break;
      case "store": { const value=stack.pop(); vars.set(arg,value); emit("variable-write",`Write ${arg}`,{name:arg,value:summary(value)},line); break; }
      case "neg": stack.push(integer(-stack.pop())); break;
      case "array": { const value=stack.splice(stack.length-arg,arg); stack.push(value); emit("allocation","Create array",{length:value.length},line); break; }
      case "sort": vars.get(arg).sort(ascending); emit("operation",`Sort ${arg}`,{},line); break;
      case "sortedList": { const value="["+stack.pop().slice().sort(ascending).join(", ")+"]"; write(value); emit("output","Write sorted output",{value},line); break; }
      case "printEach": {
        const values = stack.pop();
        const separator = arg && typeof arg === "object" ? arg.separator : arg;
        const item = arg && typeof arg === "object" ? arg.item : undefined;
        runtimeGuard(Array.isArray(values) && values.length <= 256, line, "The loop input exceeds the bounded Quick trace limit.");
        for (let iteration = 0; iteration < values.length; iteration += 1) {
          const value = values[iteration];
          if (item) {
            vars.set(item, value);
            emit("variable-write",`Set ${item}`,{name:item,value},line);
          }
          emit("loop-check",`Visit ${item || "item"} at index ${iteration}`,{index:iteration,value},line);
          write(String(value)+separator, line);
          emit("output","Write value",{value,index:iteration},line);
        }
        break;
      }
      case "print": { const value=String(stack.pop()); write(value, line); emit("output","Write value",{value},line); break; }
      case "text": write(arg, line); emit("output","Write text",{value:arg.slice(0,120)},line); break;
      default: {
        const b=stack.pop(), a=stack.pop();
        if (op==="/" || op==="%") runtimeGuard(b!==0 && !(a===-2147483648 && b===-1), line, "Division or remainder by zero is not defined for this program.");
        const n=op==="+" ? a+b : op==="-" ? a-b : op==="*" ? a*b :
          op==="/" ? Math.trunc(a/b) : language==="python" && a%b && (a<0)!==(b<0) ? a%b+b : a%b;
        stack.push(integer(n));
      }
    }
  }
  runtimeGuard(stack.length===0, ops.at(-1)?.[2] ?? 1, "The Quick runtime could not reduce the program to a complete result.");
  return trace ? {stdout,events,truncated} : stdout;
}

export function quickResult(language,code,stdin,trace=false) {
  const start=performance.now();
  try {
    const tracing=trace === true;
    const result=execute(compileQuick(language,code),language,stdin,tracing);
    const stdout=tracing ? result.stdout : result;
    return {success:true, stdout, stderr:"", exit_code:0, execution_time:(performance.now()-start)/1000,
      ...(tracing ? {trace:{version:"bountyforge-runtime-v1",evidence:"runtime-trace",complete:!result.truncated,truncated:result.truncated,events:result.events,executionMs:performance.now()-start}} : {})};
  } catch (e) {
    if (e && typeof e === "object" && e.__quickRuntimeFailure === true) {
      const tracing = trace === true;
      if (!tracing) return null;
      const runtimeTrace = {
        version:"bountyforge-runtime-v1", evidence:"runtime-trace", complete:true, truncated:false,
        events:[{id:"runtime-diagnostic",kind:"diagnostic",line:e.line,label:e.reason,evidence:"runtime-trace",payload:{reason:e.reason}}],
        executionMs:performance.now()-start,
      };
      return {success:false, stdout:"", stderr:e.reason, exit_code:1, execution_time:(performance.now()-start)/1000, trace:runtimeTrace};
    }
    if (e!==unsupported) throw e;
    return null;
  }
}

if (typeof WorkerGlobalScope !== "undefined" && self instanceof WorkerGlobalScope) {
  self.onmessage = ({data}) => {
    try { self.postMessage(quickResult(data.language,data.code,data.stdin,data.trace === true)); }
    catch { self.postMessage(null); }
  };
}
