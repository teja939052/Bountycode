// Formative simulations only. No evidence, rewards or network authority.
const BINDINGS = Object.freeze({
  "kinetic.pseudocode.010.v1": {
    "skill": "pseudocode.off_by_one_detection",
    "kind": "loop"
  },
  "kinetic.sql.011.v2": {
    "skill": "sql.left_join",
    "kind": "join"
  },
  "kinetic.quant.008.v2": {
    "skill": "aptitude.profit_loss",
    "kind": "profit"
  },
  "kinetic.os.extension.040.v3": {
    "skill": "os.deadlocks",
    "kind": "deadlock"
  }
});
export function experimentKind(slug,skill){const entry=Object.hasOwn(BINDINGS,slug)?BINDINGS[slug]:null;return entry&&entry.skill===skill?entry.kind:null}

export function loopIndices(last){if(!Number.isInteger(last)||last<0||last>20)throw new RangeError("Unsupported inclusive loop bound");return Array.from({length:last+1},(_,i)=>i)}

export function joinRows(customers,orders,mode){if(mode!=="left"&&mode!=="inner")throw new RangeError("Unsupported join");return customers.flatMap(id=>{const matches=orders.filter(o=>o.customer===id).map(o=>[id,o.id]);return matches.length?matches:mode==="left"?[[id,null]]:[]})}

export function profitPercent(cost,selling){if(!Number.isFinite(cost)||cost<=0||!Number.isFinite(selling)||selling<0)throw new RangeError("Invalid price");return (selling-cost)/cost*100}

export function hasWaitCycle(edges){const graph=new Map();for(const [a,b] of edges){if(!graph.has(a))graph.set(a,[]);graph.get(a).push(b)}const visiting=new Set(),done=new Set();function visit(n){if(visiting.has(n))return true;if(done.has(n))return false;visiting.add(n);for(const v of graph.get(n)||[])if(visit(v))return true;visiting.delete(n);done.add(n);return false}return [...graph.keys()].some(visit)}
