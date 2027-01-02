// Bounded structural evidence from CPython's actual parser, never a simulation
// or a runtime event. Only called before an explicitly traced student run.
export const MAX_PYTHON_AST_NODES=256;
export const MAX_PYTHON_AST_DEPTH=32;
export const MAX_PYTHON_AST_SOURCE=65536;
export const PYTHON_AST_SOURCE=`
import ast as __bf_ast
import json as __bf_ast_json
def __bf_parse_ast(source):
    try:
        root = __bf_ast.parse(source, filename='<student>', mode='exec')
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return ''
    stack = [(root, None, 'root', 0)]
    nodes = []
    truncated = False
    while stack:
        node, parent, field, depth = stack.pop()
        if len(nodes) >= ${MAX_PYTHON_AST_NODES}:
            truncated = True
            break
        index = len(nodes)
        item = {'id':index, 'parent':parent, 'field':field, 'kind':type(node).__name__}
        coords = [getattr(node, k, None) for k in ('lineno','col_offset','end_lineno','end_col_offset')]
        if all(type(n) is int for n in coords):
            item['span'] = coords
        nodes.append(item)
        children = []
        for name, value in __bf_ast.iter_fields(node):
            if isinstance(value, __bf_ast.AST):
                children.append((value, index, name, depth+1))
            elif isinstance(value, list):
                for n, child in enumerate(value):
                    if isinstance(child, __bf_ast.AST):
                        children.append((child, index, name+'['+str(n)+']', depth+1))
        if depth >= ${MAX_PYTHON_AST_DEPTH} and children:
            truncated = True
        else:
            stack.extend(reversed(children))
    return __bf_ast_json.dumps({'nodes':nodes, 'truncated':truncated}, separators=(',',':'))
__bf_parse_ast(__bf_ast_source)
`;

// Same UTF-16 cache identity as compilerVisualCodeHash. The transport's exact
// run ID and active draft revision are authoritative; this is not a grade hash.
export function pythonAstSourceHash(source){
 let hash=2166136261;
 for(let i=0;i<source.length;i++){hash^=source.charCodeAt(i);hash=Math.imul(hash,16777619);}
 return (hash>>>0).toString(16).padStart(8,"0");
}
export function projectPythonAst(raw,source){
 if(typeof raw!=="string"||raw.length>131072||typeof source!=="string"||source.length>MAX_PYTHON_AST_SOURCE)return undefined;
 for(const ch of source)if(ch.length===1&&ch.charCodeAt(0)>=0xd800&&ch.charCodeAt(0)<=0xdfff)return undefined;
 let parsed;try{parsed=JSON.parse(raw);}catch{return undefined;}
 if(typeof parsed?.truncated!=="boolean"||!Array.isArray(parsed.nodes)||!parsed.nodes.length||parsed.nodes.length>MAX_PYTHON_AST_NODES)return undefined;
 const lines=source.split(/\r\n|\r|\n/),maps=new Map(),encoder=new TextEncoder(),nodes=[],depth=[];
 function column(line,byte){
  if(!Number.isSafeInteger(line)||line<1||line>lines.length||!Number.isSafeInteger(byte)||byte<0)return undefined;
  if(!maps.has(line)){
   const map=new Map([[0,1]]);let bytes=0,units=1;
   for(const ch of lines[line-1]){bytes+=encoder.encode(ch).length;units+=ch.length;map.set(bytes,units);}
   maps.set(line,map);
  }
  return maps.get(line).get(byte);
 }
 for(const n of parsed.nodes){
  const index=nodes.length;
  if(!n||n.id!==index||typeof n.kind!=="string"||!/^\w{1,64}$/.test(n.kind)||
     typeof n.field!=="string"||!/^[A-Za-z_]\w{0,47}(?:\[\d{1,6}\])?$/.test(n.field)||
     (index===0?n.parent!==null||n.kind!=="Module"||n.field!=="root":!Number.isSafeInteger(n.parent)||n.parent<0||n.parent>=index))return undefined;
  depth[index]=index===0?0:depth[n.parent]+1;if(depth[index]>MAX_PYTHON_AST_DEPTH)return undefined;
  let span;
  if(n.span!==undefined){
   if(!Array.isArray(n.span)||n.span.length!==4)return undefined;
   const [startLine,startByte,endLine,endByte]=n.span,startColumn=column(startLine,startByte),endColumn=column(endLine,endByte);
   if(startColumn===undefined||endColumn===undefined||endLine<startLine||endLine===startLine&&endColumn<startColumn)return undefined;
   span={startLine,startColumn,endLine,endColumn};
  }
  nodes.push({id:index,parent:n.parent,field:n.field,kind:n.kind,...(span?{span}:{})});
 }
 return {version:"bountyforge-parsed-ast-v1",evidence:"parsed-ast",language:"python",parser:"CPython ast",sourceHash:pythonAstSourceHash(source),sourceLength:source.length,truncated:parsed.truncated,nodes};
}
