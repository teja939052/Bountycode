import Lottie from "lottie-react";
import {useReducedMotion} from "framer-motion";
import {Award} from "lucide-react";
import animationData from "./earnedBadgeMotion.json";
/** Purely visual acknowledgment of a server-recorded milestone. Never writes a reward. */
export default function EarnedBadgeMotion(){const reduced=useReducedMotion();return <div aria-hidden="true" className="mx-auto w-36">{reduced?<Award className="mx-auto h-16 w-16 text-emerald-800"/>:<Lottie animationData={animationData} loop={false} autoplay/>}</div>}
