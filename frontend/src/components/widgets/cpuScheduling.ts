export type Process = { id: string; arrival: number; burst: number };
export type Policy = "fcfs" | "sjf" | "rr";
export type Slice = { id: string | null; start: number; end: number };
export type ProcessResult = Process & { completion: number; turnaround: number; waiting: number; response: number };
export function scheduleCpu(input: Process[], policy: Policy, quantum = 2): { slices: Slice[]; results: ProcessResult[] } {
  if (!["fcfs", "sjf", "rr"].includes(policy) || !Number.isInteger(quantum) || quantum < 1 || quantum > 100) throw Error("Invalid scheduling parameters");
  if (!input.length || input.length > 12 || new Set(input.map(p=>p.id)).size !== input.length || input.some(p=>!p.id || !Number.isInteger(p.arrival) || p.arrival < 0 || p.arrival > 100 || !Number.isInteger(p.burst) || p.burst < 1 || p.burst > 100)) throw Error("Use 1–12 unique processes with arrival 0–100 and burst 1–100");
  const pending = input.map((p,index)=>({...p,index,remaining:p.burst,first:-1,completion:-1})).sort((a,b)=>a.arrival-b.arrival || a.index-b.index);
  const ready: typeof pending = [];
  const all = [...pending];
  const slices: Slice[] = [];
  let now=0;
  function admit(){while(pending.length && pending[0].arrival<=now) ready.push(pending.shift()!);}
  while(pending.length || ready.length){
    admit();
    if(!ready.length){
      const until=pending[0].arrival;
      if(until>now) slices.push({id:null,start:now,end:until});
      now=until;admit();
    }
    if(policy==="sjf") ready.sort((a,b)=>a.burst-b.burst || a.arrival-b.arrival || a.index-b.index);
    const p=ready.shift()!;
    if(p.first<0)p.first=now;
    const duration=policy==="rr"?Math.min(p.remaining,quantum):p.remaining;
    slices.push({id:p.id,start:now,end:now+duration});
    now+=duration;p.remaining-=duration;
    admit();
    if(p.remaining)ready.push(p);else p.completion=now;
  }
  return {slices,results:all.sort((a,b)=>a.index-b.index).map(p=>({id:p.id,arrival:p.arrival,burst:p.burst,completion:p.completion,turnaround:p.completion-p.arrival,waiting:p.completion-p.arrival-p.burst,response:p.first-p.arrival}))};
}
