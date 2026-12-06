import {Navigate} from "react-router-dom";
/** Legacy track completion accepted a fabricated score. Use canonical preparation instead. */
export default function CompanyTracks(){return <Navigate to="/prepare?area=companies" replace/>}
