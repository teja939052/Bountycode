// Optional browser storage must never hold a runtime request hostage.
export function withinStorageBudget(operation, ms=800) {
  return new Promise(resolve=>{
    let settled=false;
    const finish=value=>{if(!settled){settled=true;clearTimeout(timer);resolve(value);}};
    const timer=setTimeout(()=>finish(undefined),ms);
    Promise.resolve().then(operation).then(finish,()=>finish(undefined));
  });
}
