import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {quickResult} from "./host/bountyforge/quick/compiler.mjs";

const c=body=>'#include <stdio.h>\nint main(void){'+body+'}';
const cpp=body=>'#include <iostream>\n#include <vector>\n#include <algorithm>\nint main(){'+body+'}';
const java=body=>'import java.util.Scanner;\npublic class Main {public static void main(String[] args){'+body+'}}';
const cases=[
  ["python","text = input().strip()\nprint(text.upper())","  bountyCode  \n","BOUNTYCODE\n"],
  ["java",java("Scanner sc=new Scanner(System.in);System.out.println(sc.nextInt()+1);").replace("util.Scanner","util.*"),"-81","-80\n"],
  ["c", c('int x;scanf("%d",&x);printf("%d %d\\n",x*7-2,(x+11)%7);'),"-5","-37 6\n"],
  ["cpp",cpp('int x;std::cin>>x; std::cout << "n=" << x/2 << std::endl;'),"-17","n=-8\n"],
  ["cpp",cpp("std::vector<int> t{0,2,-9,2};std::sort(t.begin(),t.end());for(int z:t){std::cout<<z<<' ';}"),"","-9 0 2 2 "],
  ["python",'a = int(input())\nb = int(input())\nprint(a%b,a*b+11)',"-11\n3\n","1 -22\n"],
  ["python","values = [2, -91, 4, 2]\nprint(sorted(values))\nprint(sorted([2,1]))","","[-91, 2, 2, 4]\n[1, 2]\n"],
  ["java",java("Scanner in=new Scanner(System.in); int a=in.nextInt(); int b=in.nextInt(); System.out.println(a*b-10);"),"3 -5","-25\n"],
  ["java",java('System.out.print("Hello");System.out.println(8+4*2);'),"","Hello16\n"],
];
const page=readFileSync(new URL("../frontend/src/pages/PublicCompiler.tsx",import.meta.url),"utf8");
for (const [language,output] of Object.entries({c:"42\n",cpp:"1 2 3 4 \n",python:"[1, 2, 3, 4]\n",java:"42\n"})) {
  const raw=page.split("  "+language+": { name: ")[1].split("starter: ")[1].split(String.fromCharCode(96))[1];
  const code=JSON.parse('"'+raw.replaceAll('"','\\"')+'"');
  cases.push([language,code,"41",output]);
}
for (const [i,[language,source,input,stdout]] of cases.entries()) {
  test(language+" real program "+i,()=>{
    const result=quickResult(language,source,input);
    assert.equal(result?.stdout,stdout);
    assert.equal(result.exit_code,0);
  });
}
test("no state or input survives a run",()=>{
  for (let a=-30;a<30;a++) {
    const code="a=int(input())\nprint(a*3+"+(a+31)+")";
    assert.equal(quickResult("python",code,String(a)).stdout,String(a*4+31)+"\n");
    assert.equal(quickResult("python","print(a)",""),null);
  }
});
test("uncertain semantics, errors and oversized programs always go to full tools",()=>{
  for (const [lang,source,input=""] of [
    ["c",c('printf("%d",1/0);')],["c",c('int x; scanf("%d",&x); printf("%d",x);'),"bad"],
    ["c",c('printf("%d", 2147483647+1);')],["cpp",cpp("std::cout << unknown;")],
    ["cpp",cpp("std::cout << 1; unexpected")],["java",java("System.out.println(3.5);")],
    ["java",java("System.out.println(0xA);")],["java",java("int n=1;int n=2;")],
    ["python","print(__import__('os'))"],["python","while True: pass"],["python","print(1.0)"],
    ["python","print(1)\nraise RuntimeError"],["python","print(int(input()))","1 2"],
    ["python","print(1/2)"],["python","print(010)"],["python","print(1)\n".repeat(1200)],
    ["python","print("+"(".repeat(80)+"5"+")".repeat(80)+")"],
    ["python","print('a')\n  print('b')"],["python","print(2**40)"],
    ["cpp",cpp("std::vector<int> t{"+Array(150).fill(1).join(",")+'};for(int x:t)std::cout<<x<<"'+"x".repeat(450)+'";')],
  ]) assert.equal(quickResult(lang,source,input),null,lang+" "+source.slice(0,64));
});
test("generated integer differential corpus agrees with the independent reference oracle",()=>{
  const cases = [];
  for (let x = -5000; x <= 5000; x += 137) {
    const nativeRemainder = x % 5;
    const pythonRemainder = nativeRemainder < 0 ? nativeRemainder + 5 : nativeRemainder;
    const nativeExpected = String(x * 7 - 13 + nativeRemainder) + "\n";
    const pythonExpected = String(x * 7 - 13 + pythonRemainder) + "\n";
    cases.push(["c",c('int x;scanf("%d",&x);printf("%d\\n",x*7-13+x%5);'),String(x),nativeExpected]);
    cases.push(["cpp",cpp('int x;std::cin>>x;std::cout << x*7-13+x%5 << std::endl;'),String(x),nativeExpected]);
    cases.push(["java",java('Scanner sc=new Scanner(System.in);System.out.println(sc.nextInt()*7-13+sc.nextInt()%5);'),`${x}\n${x}`,nativeExpected]);
    cases.push(["python","x = int(input())\nprint(x*7-13+x%5)",String(x),pythonExpected]);
  }
  for (const [language,source,input,expected] of cases) {
    const result = quickResult(language,source,input);
    assert.ok(result, `${language} should stay in Quick for a generated safe integer program`);
    assert.equal(result.stdout,expected,`${language} ${input}`);
  }
  for (const [language,source,input] of [
    ["c",c('int x;scanf("%d",&x);printf("%d",x*2147483647);'),"2"],
    ["cpp",cpp('int x;std::cin>>x;std::cout << x*2147483647;'),"2"],
    ["java",java('Scanner sc=new Scanner(System.in);System.out.println(sc.nextInt()*2147483647);'),"2"],
    ["python","x = int(input())\nprint(x*2147483647)","2"],
  ]) assert.equal(quickResult(language,source,input),null,`${language} overflow must route to Full`);
});
if (process.env.BF_QUICK_FIXTURES) {
  const {writeFileSync}=await import("node:fs");
  writeFileSync(process.env.BF_QUICK_FIXTURES,JSON.stringify(cases));
}
