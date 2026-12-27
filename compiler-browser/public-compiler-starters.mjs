// Read the exact static public editor templates, not normalized copies.
// Changing frontend source automatically invalidates the artifact key.
import ts from "../frontend/node_modules/typescript/lib/typescript.js";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
export function publicCompilerStarters(){
  const source=ts.createSourceFile("PublicCompiler.tsx",readFileSync(new URL("../frontend/src/pages/PublicCompiler.tsx",import.meta.url),"utf8"),ts.ScriptTarget.Latest,true,ts.ScriptKind.TSX);
  let meta;
  const visit=node=>{
    if(ts.isVariableDeclaration(node)&&node.name.getText(source)==="LANGUAGE_META")meta=node.initializer;
    ts.forEachChild(node,visit);
  };
  visit(source);assert(meta&&ts.isObjectLiteralExpression(meta));
  const field=(node,key)=>node.properties.find(p=>ts.isPropertyAssignment(p)&&p.name.getText(source)===key)?.initializer;
  const literal=node=>{
    assert(node&&(ts.isStringLiteral(node)||ts.isNoSubstitutionTemplateLiteral(node)),"Starter must be a static literal");
    return node.text;
  };
  const result=[];
  for(const language of ["c","cpp","java"]){
    const node=field(meta,language);
    assert(node&&ts.isObjectLiteralExpression(node));
    result.push({language,id:"starter",source:literal(field(node,"starter"))});
    const examples=field(node,"examples");
    assert(examples&&ts.isArrayLiteralExpression(examples));
    examples.elements.forEach((example,i)=>{
      assert(ts.isObjectLiteralExpression(example));
      result.push({language,id:"example-"+i,source:literal(field(example,"code"))});
    });
  }
  return result;
}
