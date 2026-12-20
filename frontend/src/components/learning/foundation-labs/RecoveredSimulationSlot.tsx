import FoundationDemo from "./FoundationDemo";
import type {Demo} from "./contracts";
import {recoveredSimulationIdentity} from "./recoveredSimulationIdentities";
import {matchesLearningBinding} from "../learningBindingIdentity";
import {sqlOperationLabs,sqlOperationBindings} from "./sqlOperationLabs";
import {systemsNetworkLabs,systemsNetworkBindings} from "./systemsNetworkLabs";
import {quantClosureLabs,quantClosureBindings} from "./quantClosureLabs";
import {dbmsLabs,dbmsBindings} from "./dbmsLabs";
import {oopLabs,oopBindings} from "./oopLabs";
import {sqlRelationalLabs,sqlRelationalBindings} from "./sqlRelationalLabs";
import {osStateLabs,osStateBindings} from "./osStateLabs";
import {networkProtocolLabs,networkProtocolBindings} from "./networkProtocolLabs";
import {gitWorkflowLabs,gitWorkflowBindings} from "./gitWorkflowLabs";

// Keep recovered models separate from the existing Cresnel/golden registry.
const demoGroups=[sqlOperationLabs,systemsNetworkLabs,quantClosureLabs,dbmsLabs,oopLabs,sqlRelationalLabs,osStateLabs,networkProtocolLabs,gitWorkflowLabs];
const bindingGroups=[sqlOperationBindings,systemsNetworkBindings,quantClosureBindings,dbmsBindings,oopBindings,sqlRelationalBindings,osStateBindings,networkProtocolBindings,gitWorkflowBindings];
export const recoveredDemos:Readonly<Record<string,Demo>>=Object.fromEntries(demoGroups.flat().map(d=>[d.id,d]));
export const recoveredSimulationBindings:Readonly<Record<string,string>>=Object.assign({},...bindingGroups);

export default function RecoveredSimulationSlot({lessonSlug,lesson,preferredLanguage}:{lessonSlug:string;lesson:{version?:string;skill_id?:string};preferredLanguage:string}){
 const identity=recoveredSimulationIdentity(lessonSlug);
 if(!matchesLearningBinding(lesson,identity)||!Object.prototype.hasOwnProperty.call(recoveredSimulationBindings,lessonSlug))return null;
 const demo=recoveredDemos[recoveredSimulationBindings[lessonSlug]];
 return demo?<FoundationDemo key={lessonSlug+":"+demo.id+":"+preferredLanguage} demo={demo} preferredLanguage={preferredLanguage}/>:null;
}
