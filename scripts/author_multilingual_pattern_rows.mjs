export function buildRows(plan,groupId,specs,settings={}){
 const group=plan.patterns.find(g=>g.id===groupId);
 if(!group)throw Error("missing group");
 const standards={c:"c17",cpp:"c++17",python:"python3",java:"java17"};
 const rows=specs.map(s=>{
 const [number,concept,fixtures,body,py,q,answer,wrong,hints,transfer,cost,libs,pitfalls,custom={}]=s;
 const u=group.units[number-1],id="kinetic.dsa.pattern."+groupId+"."+String(number).padStart(2,"0")+".v3";
 if(!u||u.status!=="PLANNED")throw Error("invalid plan identity "+id);
 const build=(lang,a,k,m)=>{
  let text=(custom[lang]??(lang==="python"?py:body));
  const sub=z=>z.replaceAll("ARG2",String(m??0)).replaceAll("ARG",String(k??0));
  text=sub(text);
  if(lang!=="python"){
   text=text.replace(/\b(W?BUF)\((\w+),([^;)]+)\);/g,(_,kind,name,size)=>{let ty=kind==="WBUF"?"WIDE":"int";return lang==="java"?ty+"[] "+name+"=new "+ty+"["+size+"];":ty+" "+name+"["+size+"]={0};"});
   text=text.replace(/\bSEQ\((\w+),([^;)]+)\);/g,(_,name,size)=>lang==="c"?'for(int z=0;z<'+size+';z++){if(z)putchar(32);printf("%lld",(long long)'+name+'[z]);}putchar(10);':lang==="cpp"?'for(int z=0;z<'+size+';z++){if(z)std::cout<<" ";std::cout<<'+name+'[z];}std::cout<<"\\n";':'for(int z=0;z<'+size+';z++){if(z>0)System.out.print(" ");System.out.print('+name+'[z]);}System.out.println();');
   text=text.replace(/\bPAIR\(([^,;]+),([^;]+)\);/g,(_,x,y)=>lang==="c"?'printf("%lld %lld\\n",(long long)('+x+'),(long long)('+y+'));':lang==="cpp"?'std::cout<<('+x+')<<" "<<('+y+')<<"\\n";':'System.out.println(('+x+')+" "+('+y+'));');
  }
  if(lang==="python")return "a=["+a.join(",")+"]\nn=len(a)\n"+text+"\n";
  if(lang==="c"){
   text=text.replaceAll("WIDE","long long").replaceAll("CAST","(long long)").replaceAll("ABS","llabs");
   text=text.replace(/RESULT\(([^;\n]+?)\);/g,(_,x)=>'printf("%lld\\n",(long long)('+x+'));');
   text=text.replaceAll("ARRAYOUT",'for(int i=0;i<n;i++){if(i)putchar(32);printf("%d",a[i]);}putchar(10);');
   return "#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <limits.h>\n"+(custom.cdecl||"")+"\nint main(void){int a["+Math.max(1,a.length)+"]={"+(a.length?a.join(","):"0")+"};int n="+a.length+";\n"+text+"\nreturn 0;}\n";
  }
  if(lang==="cpp"){
   text=text.replaceAll("WIDE","long long").replaceAll("CAST","(long long)").replaceAll("ABS","std::llabs");
   text=text.replace(/RESULT\(([^;\n]+?)\);/g,(_,x)=>'std::cout<<('+x+')<<"\\n";');
   text=text.replaceAll("ARRAYOUT",'for(int i=0;i<n;i++){if(i)std::cout<<" ";std::cout<<a[i];}std::cout<<"\\n";');
   return "#include <iostream>\n#include <vector>\n#include <algorithm>\n#include <cstdlib>\n#include <climits>\n#include <queue>\n#include <stack>\n#include <deque>\n#include <unordered_map>\n#include <unordered_set>\n#include <map>\n#include <set>\n#include <functional>\n"+(custom.cppdecl||"")+"\nint main(){std::vector<int> a={"+a.join(",")+"};int n=(int)a.size();\n"+text+"\n}\n";
  }
  text=text.replaceAll("WIDE","long").replaceAll("CAST","(long)").replaceAll("ABS","Math.abs");
  text=text.replace(/RESULT\(([^;\n]+?)\);/g,(_,x)=>'System.out.println('+x+');');
  text=text.replaceAll("ARRAYOUT",'for(int outputIndex=0;outputIndex<n;outputIndex++){if(outputIndex>0)System.out.print(" ");System.out.print(a[outputIndex]);}System.out.println();');
  return "import java.util.*;\npublic class Main{"+(custom.javadecl||"")+"\npublic static void main(String[] args){int[] a={"+a.join(",")+"};int n=a.length;\n"+text+"\n}}\n";
 };
 const lenses=Object.fromEntries(Object.keys(standards).map((lang,i)=>[lang,{overview:libs[i],library:libs[i],complexity:cost,pitfall:pitfalls[i],compile_standard:standards[lang],teaching_cases:fixtures.map(([label,a,k,out,why,m])=>({label,code:build(lang,a,k,m),illustrative_output:String(out)+"\n",reasoning:why}))}]));
 const cases=lenses.python.teaching_cases,out=String(fixtures[1][3]),other=String(fixtures[0][3]);
 const distractors=[...new Set([other,"No output","An error occurs","0","1","2","-1"].filter(x=>x!==out))].slice(0,3);
 const choice=(suffix,question,correct,others,explanation,pos)=>{let options=others.slice();options.splice(pos,0,correct);return{id:id+"."+suffix,question,options,correct_index:pos,hints,explanation}};
 const skill=settings.skill||group.candidate_skill_id;
 const row={slug:id,lesson_id:id,planning_id:u.planning_id,title:u.title,version:"1.0.0",skill_id:skill,srs_concept_tag:skill,domain:"dsa",language:"python",description:concept,concept_explanation:{title:u.title,text:concept},difficulty:"intermediate",est_minutes:15,xp_reward:0,trust_status:"UNVERIFIED",publication_status:"UNPUBLISHED",teaching_mode:"worked_example",formative_acknowledgment:"feedback_only",learning_objectives:[u.title,transfer],worked_example:{title:"Trace and implement the algorithm",problem:"Read the contract, trace the two inputs and predict the result before revealing.",code:cases[0].code,expected_stdout:cases[0].illustrative_output,explanation:concept,compile_standard:"python3",teaching_cases:cases,language_lenses:lenses},interactive_practice:[choice("practice","Predict the exact output of \""+fixtures[1][0]+"\".",out,distractors,cases[1].reasoning,number%4)],assessment:[choice("check",q,answer,wrong,concept,(number+1)%4)],transfer_task:{title:"Apply independently",problem:transfer},source_provenance:{source:"Original multilingual pattern instruction; no employer attribution"},review_state:"unverified"};
 if(fixtures.length!==2||fixtures.some(x=>!String(x[3]).trim()||!x[4])||Object.values(lenses).some(l=>new Set(l.teaching_cases.map(c=>c.code)).size!==2||l.teaching_cases.some(c=>/\b(?:ARG2|ARG|WIDE|CAST|RESULT|ARRAYOUT)\b/.test(c.code)))||[...row.interactive_practice,...row.assessment].some(q=>q.options.length!==4||new Set(q.options).size!==4||q.hints.length<2))throw Error("invalid "+id);
 return row;
 });
 return rows;
}
