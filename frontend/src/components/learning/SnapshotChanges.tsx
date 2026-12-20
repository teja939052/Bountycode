import {snapshotDelta} from "../../utils/learningTimeline.mjs";

type Cell={label:string;value:string};
type Props={before:Cell[];after:Cell[];recorded?:boolean};

/** Comparison of visible snapshots only, never a claim about execution or deletion. */
export default function SnapshotChanges({before,after,recorded=false}:Props){
 const changes=snapshotDelta(before,after);
 return <div className="rounded border p-3 text-sm" aria-label="Snapshot comparison">
  <strong>{recorded?"Changes in displayed snapshot":"What changed in this model?"}</strong>
  {changes.length?<ul className="mt-2 space-y-1">{changes.map((change,i)=><li key={i} className="break-words"><code>{change.label}</code> · {change.kind==="removed"?"not shown":change.kind==="added"?"newly shown":"changed"}: {change.before??"(not shown)"} → {change.after??"(not shown)"}</li>)}</ul>:<p>No displayed values changed.</p>}
  {recorded&&<p className="mt-2 text-xs opacity-75">Missing values are not proof that a variable was deleted. Snapshots may be partial.</p>}
 </div>;
}
