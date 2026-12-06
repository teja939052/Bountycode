import {Navigate} from "react-router-dom";
/** Legacy entry point; no compulsory diagnostic or fake completion. */
export default function OnboardingDiagnostic(){return <Navigate replace to="/prepare?area=journey"/>}
