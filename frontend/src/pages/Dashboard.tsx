import {Navigate} from "react-router-dom";
/** Legacy entry point. The canonical preparation workspace owns this activity. */
export default function Dashboard(){return <Navigate replace to="/prepare?area=today"/>}
