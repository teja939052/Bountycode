// A dedicated worker can perform a small burst of guest polls before yielding.
// A real task boundary is still required: WASI stream notifications and timers
// must not be starved by an endless microtask chain.
export async function driveGuest(poll, shouldStop, yieldTask, now, {batch=1, budgetMs=12, report=()=>{}}={}) {
  let polls=0, yields=0, pollMs=0, yieldMs=0;
  let burst=0, turnStart=now(), lastReport=turnStart;
  const snapshot=()=>({polls,yields,pollMs:Math.round(pollMs),yieldMs:Math.round(yieldMs)});
  try {
    while(!shouldStop()) {
      const before=now();
      const done=await poll();
      pollMs+=now()-before; polls++; burst++;
      if(done || shouldStop()) break;
      if(burst>=batch || now()-turnStart>=budgetMs) {
        const start=now();
        await yieldTask();
        yieldMs+=now()-start; yields++;
        burst=0; turnStart=now();
        if(turnStart-lastReport>=1000){report(snapshot());lastReport=turnStart;}
      }
    }
  } finally { report(snapshot()); }
}
