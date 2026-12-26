import type {ReactNode} from "react";
import type {Demo} from "./contracts";
import type {Snapshot,sampleTrace} from "./simulationTrace";
import PacketTracer from "../../visual-primitives/PacketTracer";
import MathCanvas,{mathSceneIds} from "../../visual-primitives/MathCanvas";
import RelationalGrid,{relationalSceneIds} from "../../visual-primitives/RelationalGrid";
import SchedulerTrack,{schedulerSceneIds} from "../../visual-primitives/SchedulerTrack";
import ElasticContainer,{elasticSceneIds} from "../../visual-primitives/ElasticContainer";
import ArrayShiftScene,{arrayShiftSceneIds} from "../../visual-primitives/ArrayShiftScene";
import MemoryAllocationScene,{memoryAllocationSceneIds} from "../../visual-primitives/MemoryAllocationScene";
import QueryOperationScene,{queryOperationIds} from "../../visual-primitives/QueryOperationScene";
import NetworkProtocolScene,{networkSceneIds} from "../../visual-primitives/NetworkProtocolScene";
import AlgorithmTrackScene,{algorithmSceneIds} from "../../visual-primitives/AlgorithmTrackScene";
import DependencyScene,{dependencySceneIds} from "../../visual-primitives/DependencyScene";
import GitHistoryScene,{gitHistorySceneIds} from "../../visual-primitives/GitHistoryScene";
import ObjectReferenceScene,{objectReferenceIds} from "../../visual-primitives/ObjectReferenceScene";
import TransactionScene,{transactionSceneIds} from "../../visual-primitives/TransactionScene";
import ConcurrencyScene,{concurrencySceneIds} from "../../visual-primitives/ConcurrencyScene";
import LoopPictureScene,{loopPictureIds} from "../../visual-primitives/LoopPictureScene";
import EquationWorkshop,{equationSceneIds} from "../../visual-primitives/EquationWorkshop";
import EngineeringWorkflowScene,{engineeringSceneIds} from "../../visual-primitives/EngineeringWorkflowScene";
import ProcessLifecycleScene,{lifecycleSceneIds} from "../../visual-primitives/ProcessLifecycleScene";
import DatabaseDesignScene,{databaseDesignIds} from "../../visual-primitives/DatabaseDesignScene";
import FrequencyScene from "../../visual-primitives/FrequencyScene";
import ObjectContractScene,{objectContractIds} from "../../visual-primitives/ObjectContractScene";
import NetworkPolicyScene,{networkPolicyIds} from "../../visual-primitives/NetworkPolicyScene";
type Props={demo:Demo;values:Record<string,number>;sample:ReturnType<typeof sampleTrace>;trace:readonly Snapshot[]};
type Adapter={ids:readonly string[];render:(props:Props)=>ReactNode};
// Exact demo identity; no title matching or generic fallback.
const adapters:readonly Adapter[]=[
 {ids:["cn-ipv4-ttl"],render:({demo,values,sample,trace})=><PacketTracer before={sample.before} after={sample.after} phase={sample.phase} hops={values.hops} initialTTL={values.ttl}/>},
 {ids:mathSceneIds,render:({demo,values,sample,trace})=><MathCanvas id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:relationalSceneIds,render:({demo,values,sample,trace})=><RelationalGrid id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:schedulerSceneIds,render:({demo,values,sample,trace})=><SchedulerTrack id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:elasticSceneIds,render:({demo,values,sample,trace})=><ElasticContainer before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:arrayShiftSceneIds,render:({demo,values,sample,trace})=><ArrayShiftScene id={demo.id} before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:memoryAllocationSceneIds,render:({demo,values,sample,trace})=><MemoryAllocationScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:queryOperationIds,render:({demo,values,sample,trace})=><QueryOperationScene id={demo.id} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:networkSceneIds,render:({demo,values,sample,trace})=><NetworkProtocolScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:algorithmSceneIds,render:({demo,values,sample,trace})=><AlgorithmTrackScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:dependencySceneIds,render:({demo,values,sample,trace})=><DependencyScene before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:gitHistorySceneIds,render:({demo,values,sample,trace})=><GitHistoryScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:objectReferenceIds,render:({demo,values,sample,trace})=><ObjectReferenceScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:transactionSceneIds,render:({demo,values,sample,trace})=><TransactionScene id={demo.id} before={sample.before} after={sample.after} phase={sample.phase} history={trace.slice(0,sample.current.step+1).map(s=>s.frame)}/>},
 {ids:concurrencySceneIds,render:({demo,values,sample,trace})=><ConcurrencyScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:loopPictureIds,render:({demo,values,sample,trace})=><LoopPictureScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} history={trace.slice(0,sample.current.step+1).map(s=>s.frame)}/>},
 {ids:equationSceneIds,render:({demo,values,sample,trace})=><EquationWorkshop id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:engineeringSceneIds,render:({demo,values,sample,trace})=><EngineeringWorkflowScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame} history={trace.slice(0,sample.current.step+1).map(s=>s.frame)}/>},
 {ids:lifecycleSceneIds,render:({demo,values,sample,trace})=><ProcessLifecycleScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:databaseDesignIds,render:({demo,values,sample,trace})=><DatabaseDesignScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:["hashing"],render:({demo,values,sample,trace})=><FrequencyScene values={values} before={sample.before} after={sample.after} phase={sample.phase}/>},
 {ids:objectContractIds,render:({demo,values,sample,trace})=><ObjectContractScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
 {ids:networkPolicyIds,render:({demo,values,sample,trace})=><NetworkPolicyScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>},
];
export function missionSceneMatchCount(id:string){return adapters.filter(a=>a.ids.includes(id)).length}
export default function MissionScene(props:Props){
 const matches=adapters.filter(a=>a.ids.includes(props.demo.id));
 if(matches.length!==1)return <div role="status" className="p-4 text-sm">Scene {matches.length?"has conflicting bindings":"is awaiting a dedicated composition"}. This lesson is not ready for visual review.</div>;
 return <div data-mission-scene={props.demo.id}>{matches[0].render(props)}</div>;
}
