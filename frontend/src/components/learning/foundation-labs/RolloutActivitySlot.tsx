import FoundationDemo from "./FoundationDemo";
import {rolloutActivityModels} from "./rolloutActivityRegistry";
/** Only the existing authenticated formative DTO can select an allowlisted model. */
export default function RolloutActivitySlot({modelId,preferredLanguage}:{modelId:string;preferredLanguage:string}){
 const lab=Object.prototype.hasOwnProperty.call(rolloutActivityModels,modelId)?rolloutActivityModels[modelId]:undefined;
 if(!lab)return <p role="status">This interactive activity is unavailable. Continue with the authored explanation.</p>;
 return <FoundationDemo demo={lab} preferredLanguage={preferredLanguage}/>;
}
