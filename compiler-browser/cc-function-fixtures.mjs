// Shared native and browser fixtures. Contract/source are invariant within each group.
export const groups={
 c:[
  {name:"mix",contract:{name:"mix",parameters:["int","bool","int[]","int[]"],returns:"int",receiver:"free"},source:"int mix(int x,bool b,int*a,int n,int*c,int m){return b ? x : n-m;}",samples:[["[-2147483648,true,[1,2],[]]","-2147483648"],["[2147483647,false,[],[-3]]","-1"],["[2147483647,true,[],[]]","2147483647"]]},
  {name:"bool",contract:{name:"ready",parameters:[],returns:"bool",receiver:"free"},source:"bool ready(void){return true;}",samples:[["[]","true"],["[]","true"]]}
 ],
 cpp:[
  {name:"mix",contract:{name:"mix",parameters:["int","bool","int[]","int[]"],returns:"int",receiver:"free"},source:"int mix(int x,bool b,std::vector<int>a,std::vector<int>c){return b?x:static_cast<int>(a.size())-static_cast<int>(c.size());}",samples:[["[-2147483648,true,[1,2],[]]","-2147483648"],["[2147483647,false,[],[-3]]","-1"],["[2147483647,true,[],[]]","2147483647"]]},
  {name:"bool",contract:{name:"ready",parameters:[],returns:"bool",receiver:"free"},source:"bool ready(){return true;}",samples:[["[]","true"],["[]","true"]]},
  {name:"static-vector",contract:{name:"values",parameters:["int[]"],returns:"int[]",receiver:"static"},source:"class Solution{public:static std::vector<int> values(std::vector<int>a){return a;}};",samples:[["[[1,-3]]","[1,-3]"],["[[]]","[]"]]},
  {name:"solution",contract:{name:"solve",parameters:["int"],returns:"int",receiver:"solution"},source:"class Solution{public:int solve(int x){return x;}};",samples:[["[4]","4"],["[-8]","-8"]]}
 ]
};
export function functionLabels(language){return groups[language].flatMap(g=>g.samples.map((_,i)=>"cc-function:"+g.name+":"+(i+1)));}
export async function loadHarness(){
 const {readFileSync}=await import("node:fs");
 const {stripTypeScriptTypes}=await import("node:module");
 const source=readFileSync(new URL("../frontend/src/services/browserFunctionHarness.ts",import.meta.url),"utf8");
 return import("data:text/javascript;base64,"+Buffer.from(stripTypeScriptTypes(source,{mode:"strip"})).toString("base64"));
}
