// Independent C++ observable behavior comparison, using real browser workers.
import {chromium} from 'playwright';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve,extname} from 'node:path';
import assert from 'node:assert/strict';
const [base,candidate]=process.argv.slice(2);assert(base&&candidate);
const fixtures=[
 {id:'state-input',source:'#include <iostream>\nint main(){static int n=0;int x;std::cin>>x;std::cout<<(x+7)<<"/"<<++n<<"\\n";}',stdin:'35\n',stdout:'42/1\n'},
 {id:'vector',source:'#include <iostream>\n#include <vector>\n#include <algorithm>\nint main(){std::vector<int> x{3,1,2};std::sort(x.begin(),x.end());for(int v:x)std::cout<<v;}',stdout:'123'},
 {id:'map',source:'#include <iostream>\n#include <map>\nint main(){std::map<int,int> m{{2,7},{1,4}};for(auto [k,v]:m)std::cout<<k<<":"<<v<<";";}',stdout:'1:4;2:7;'},
 {id:'macro-before-headers',source:'#define VALUE 13\n#include <iostream>\nint main(){std::cout<<VALUE;}',stdout:'13'},
 {id:'conditional-headers',source:'#include <iostream>\n#if 1\n#include <vector>\n#endif\nint main(){std::vector<int> x{4,5};std::cout<<x[1];}',stdout:'5'},
 {id:'duplicate-header',source:'#include <iostream>\n#include <iostream>\nint main(){std::cout<<"hello";}',stdout:'hello'},
 {id:'bad-syntax',source:'#include <iostream>\nint main(){int x = ;}',error:true},
 {id:'recovery',source:'#include <iostream>\nint main(){std::cout<<"recovered";}',stdout:'recovered'}
];
const h=b=>createHash('sha256').update(b).digest('hex');
const browser=await chromium.launch({executablePath:process.env.BOUNTYFORGE_CHROMIUM_PATH,args:['--no-sandbox','--disable-dev-shm-usage']});
try{
 const baseline=new Map();
 for(const rootArg of [base,candidate]){
  const root=resolve(rootArg),inventory=readFileSync(resolve(root,'runtime-inventory.json')),entries=new Map(JSON.parse(inventory).map(e=>[e.path,e]));
  for(const [p,e] of entries){const b=readFileSync(resolve(root,p));assert.equal(b.length,e.size);assert.equal(h(b),e.sha256);}
  const context=await browser.newContext({serviceWorkers:'block'}),origin='https://bountyforge-parity.invalid',blocked=[];
  try{
   await context.route('**/*',route=>{
    const url=new URL(route.request().url()),p=url.pathname.slice(1),headers={'cache-control':'no-store','content-security-policy':"default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'"};
    if(url.origin===origin&&p==='test')return route.fulfill({contentType:'text/html',body:'<!doctype html><title>C++ parity</title>',headers});
    if(url.origin===origin&&entries.has(p))return route.fulfill({path:resolve(root,p),contentType:['.mjs','.js'].includes(extname(p))?'text/javascript':'application/octet-stream',headers});
    blocked.push(url.href);return route.abort();
   });
   const page=await context.newPage();await page.goto(origin+'/test');
   for(const f of fixtures){
    const result=await page.evaluate(async f=>{
     if(!window.compiler)window.compiler=new Worker('/bountyforge/worker.mjs',{type:'module'});
     const wait=(w,message,ignore=()=>false)=>new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('worker deadline')),120000);
      w.onerror=e=>{clearTimeout(timer);reject(Error(e.message));};
      w.onmessage=({data})=>{if(ignore(data))return;clearTimeout(timer);resolve(data);};w.postMessage(message);
     });
     const start=performance.now();const c=await wait(window.compiler,{type:'compile-only',language:'cpp',code:f.source,stdin:''},d=>!['compiled-program','result','unavailable'].includes(d.type));
     if(c.type!=='compiled-program')return {type:c.type,result:c.result,ms:performance.now()-start};
     if(!window.guest)window.guest=new Worker('/bountyforge/cc-guest.mjs',{type:'module'});
     const r=await wait(window.guest,{bytes:c.bytes,stdin:f.stdin||''},d=>d.type!=='result');
     return {type:r.type,result:r.result,ms:performance.now()-start};
    },f);
    if(f.error){assert.equal(result.result?.success,false,JSON.stringify(result));assert.match(result.result?.compile_error||"",/error:/i); }
    else {assert.equal(result.result?.success,true,JSON.stringify(result));assert.equal(result.result.stdout,f.stdout,f.id);}
    const {success,stdout,stderr,exit_code,compile_error}=result.result;
    const observed={success,stdout,stderr,exit_code,compile_error};
    if(rootArg===base)baseline.set(f.id,observed);else assert.deepEqual(observed,baseline.get(f.id),f.id);
    console.log(JSON.stringify({version:h(inventory),id:f.id,...result}));
   }
   assert.deepEqual(blocked,[]);
  }finally{await context.close();}
 }
 console.log(JSON.stringify({pass:true,fixtures:fixtures.length}));
}finally{await browser.close();}
