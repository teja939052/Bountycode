import {Navigate,useParams} from "react-router-dom";
/** Retired legacy level player: do not increment XP on an ungraded lesson click. */
export default function LanguageLearning(){const {languageId}=useParams();const language=languageId&&["c","cpp","python","java"].includes(languageId)?languageId:"python";return <Navigate replace to={"/learn/"+language}/>;}
