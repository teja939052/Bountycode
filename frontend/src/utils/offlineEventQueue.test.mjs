import test from "node:test";
import assert from "node:assert/strict";
import {createOfflineEventQueue} from "./offlineEventQueue.mjs";

function memoryStore(){
 const rows=new Map();
 return {rows,list:async owner=>[...rows.values()].filter(row=>row.owner===owner).sort((a,b)=>a.createdAt-b.createdAt),put:async row=>rows.set(row.id,row),remove:async id=>rows.delete(id)};
}

test("replay removes only events acknowledged by the server",async()=>{
 const store=memoryStore(),queue=createOfflineEventQueue({store,now:()=>10,makeId:()=>"evt-1"});
 await queue.enqueue("student-a",{event:"page_view",path:"/dashboard"});
 const result=await queue.replay("student-a",async()=>({accepted:true}));
 assert.deepEqual(result,{acknowledged:1,conflicts:0,retried:0,remaining:0});
});

test("conflicts stay queued until explicitly retried or discarded",async()=>{
 const store=memoryStore(),queue=createOfflineEventQueue({store,makeId:()=>"evt-2"});
 await queue.enqueue("student-a",{event:"page_view",path:"/dashboard"});
 const first=await queue.replay("student-a",async()=>({conflict:{reason:"account_changed"}}));
 assert.equal(first.conflicts,1);assert.equal((await queue.list("student-a"))[0].status,"conflict");
 await queue.resolve("student-a","evt-2","retry");
 const second=await queue.replay("student-a",async()=>({recorded:true}));
 assert.equal(second.acknowledged,1);assert.equal((await queue.list("student-a")).length,0);
});

test("discard is an explicit resolution and never crosses owners",async()=>{
 const store=memoryStore(),queue=createOfflineEventQueue({store,makeId:()=>"evt-3"});
 await queue.enqueue("student-a",{event:"page_view",path:"/dashboard"});
 assert.equal((await queue.list("student-b")).length,0);
 await queue.resolve("student-a","evt-3","discard");
 assert.equal((await queue.list("student-a")).length,0);
});
