import {useParams,Navigate} from "react-router-dom";
/** The old language hub contained mock lessons, XP and streaks. All learners
 * now enter the same authenticated curriculum catalog, with a language lens. */
export default function LearningHub(){
 const {languageId}=useParams();
 const language=languageId&&["c","cpp","python","java"].includes(languageId)?languageId:"";
 return <Navigate replace to={"/lessons"+(language?"?language="+encodeURIComponent(language):"")}/>;
}
