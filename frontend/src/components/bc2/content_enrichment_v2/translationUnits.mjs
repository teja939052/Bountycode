// Bounded conceptual C preprocessing, separate compilation and symbol linking.
// It models declarations and definitions only; it never compiles learner code.
const identifier=/^[A-Za-z_][A-Za-z0-9_]*$/;
const sourceName=/^[A-Za-z_][A-Za-z0-9_]*\.c$/;
const headerName=/^[A-Za-z_][A-Za-z0-9_]*\.h$/;

function list(value,label,limit=8){
  const values=String(value??"").split(",").map(item=>item.trim()).filter(Boolean);
  if(values.length>limit)throw Error(`Use at most ${limit} ${label}.`);
  return values;
}
function unique(values,label){
  if(new Set(values).size!==values.length)throw Error(`Each ${label} must be unique.`);
}
function requireIdentifiers(values,label){
  if(values.some(value=>!identifier.test(value)))throw Error(`Use valid C identifiers for ${label}.`);
}
function frame(title,detail,headers,rows,stage){
  return {title,detail,cells:[],headers,rows,stage};
}

export const translationUnits={
  translationUnits(values){
    const sources=list(values.sources,"source files");
    const header=String(values.header??"").trim();
    const caller=String(values.caller??"").trim();
    const declarations=list(values.declarations,"declarations",24);
    const calls=list(values.calls,"calls",24);
    const definitions=list(values.definitions,"definitions",24).map(value=>{
      const parts=value.split("@");
      if(parts.length!==2)throw Error("Use symbol@source.c for each definition.");
      return {symbol:parts[0].trim(),source:parts[1].trim()};
    });
    if(!sources.length||sources.some(source=>!sourceName.test(source)))throw Error("Use one or more source files such as main.c, util.c.");
    unique(sources,"source files");
    if(!headerName.test(header))throw Error("Enter a header filename such as util.h.");
    if(!sources.includes(caller))throw Error("The calling source must be in the translation unit list.");
    requireIdentifiers(declarations,"declarations");
    requireIdentifiers(calls,"calls");
    for(const definition of definitions){
      if(!identifier.test(definition.symbol))throw Error("Use a valid C identifier for each defined symbol.");
      if(!sourceName.test(definition.source)||!sources.includes(definition.source))throw Error(`Definition ${definition.symbol} must belong to a listed .c source file.`);
    }

    const frames=[];
    frames.push(frame("List the source files","The build starts from source files, not from one combined program text.",
      ["Source file","Build role"],sources.map((source,index)=>[source,index===0?"Translation unit 1":"Translation unit "+(index+1)]),"sources"));
    frames.push(frame("Preprocess the caller",`${caller} includes ${header}; its declarations are expanded into this translation unit.`,
      ["Included header","Declaration visible to caller"],declarations.map(symbol=>[header,symbol]),"preprocess"));

    const localDefinitions=definitions.filter(definition=>definition.source===caller).map(definition=>definition.symbol);
    const missingDeclarations=calls.filter(symbol=>!declarations.includes(symbol)&&!localDefinitions.includes(symbol));
    const compileRows=sources.map(source=>[
      source,
      source===caller?`${header} declarations expanded`:"Preprocessed independently",
      source===caller&&missingDeclarations.length?"Compile error: missing declaration":"Object file produced",
    ]);
    frames.push(frame("Compile each translation unit",missingDeclarations.length
      ?`The caller uses ${missingDeclarations.join(", ")} without a visible declaration. A definition in another source file cannot repair this compile-time error.`
      :"Each source file becomes its own object file; a visible declaration does not copy another file's function body.",
      ["Source file","Preprocessor input","Compile result"],compileRows,"compile"));
    if(missingDeclarations.length)return {frames,result:"compile error"};

    const symbolRows=definitions.map(({symbol,source})=>[symbol,source,"Definition"]);
    for(const symbol of declarations){
      if(!definitions.some(definition=>definition.symbol===symbol))symbolRows.push([symbol,header,"Declaration only"]);
    }
    const counts=new Map();
    for(const {symbol} of definitions)counts.set(symbol,(counts.get(symbol)??0)+1);
    const duplicates=[...counts].filter(([,count])=>count>1).map(([symbol])=>symbol);
    const unresolved=calls.filter(symbol=>(counts.get(symbol)??0)===0);
    const output=duplicates.length?"duplicate definitions":unresolved.length?"unresolved symbol":"links successfully";
    const detail=duplicates.length
      ?`The linker found multiple external definitions for ${duplicates.join(", ")}.`
      :unresolved.length
        ?`The caller compiled, but no object file defines ${unresolved.join(", ")}.`
        :`The linker matched each called external symbol to one definition across ${sources.length} separately compiled object file(s).`;
    frames.push(frame("Link the object files",detail,["Symbol","Object source","Linker meaning"],symbolRows,"link"));
    return {frames,result:output};
  },
};
