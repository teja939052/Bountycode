import {Navigate,useLocation} from "react-router-dom";
/** Both legacy lesson URLs use the same server-backed lesson player.
 * Never render future answers or count ungraded clicks as completed activities. */
export default function ConceptWorkspace({lessonId}:{lessonId:string}){
 const {search}=useLocation();
 return <Navigate replace to={{pathname:"/lessons/"+encodeURIComponent(lessonId),search}}/>;
}
