import {Link,Navigate,useParams} from "react-router-dom";
/** Legacy mission URLs cannot submit self-reported mastery or assessment scores. */
export default function MissionShell(){
 const {missionId="next"}=useParams();
 if(missionId==="next")return <Navigate replace to="/prepare?area=today"/>;
 return <main className="mx-auto max-w-xl space-y-4 p-6"><h1 className="text-xl font-semibold">Mission unavailable</h1><p>This legacy mission does not have a connected, server-owned activity. Open your current plan to find an eligible mission.</p><Link className="underline" to="/prepare?area=today">Open current plan</Link></main>
}
