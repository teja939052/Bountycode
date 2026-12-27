import type {ReactNode} from "react";
import {focusAt,type FocusState} from "./focusModel";
export type SpotlightMaskProps={ids:readonly string[];activeIds:readonly string[];eliminatedIds:readonly string[];previous?:FocusState;phase:number;children:(id:string)=>ReactNode};
/** SVG group wrapper. Only opacity changes; active ids always take precedence. */
export default function SpotlightMask({ids,activeIds,eliminatedIds,previous,phase,children}:SpotlightMaskProps){
 const next={activeIds,eliminatedIds};
 return <g data-primitive="spotlight-mask">{ids.map(id=><g key={id} data-focus-id={id} opacity={focusAt(id,previous??next,next,phase)}>{children(id)}</g>)}</g>
}
