export const shelf=[2,5,9,14,21,28,35,48,62,77,90,104] as const;
export type SearchState={lo:number;hi:number;mid:number|null;count:number;found:boolean;finished:boolean};
export const initialSearch=():SearchState=>({lo:0,hi:shelf.length-1,mid:null,count:0,found:false,finished:false});
export function compare(target:number,state:SearchState):SearchState{
 if(state.finished)return state;
 const mid=Math.floor((state.lo+state.hi)/2),value=shelf[mid];
 if(value===target)return {...state,mid,count:state.count+1,found:true,finished:true};
 const lo=value<target?mid+1:state.lo,hi=value>target?mid-1:state.hi;
 return {lo,hi,mid,count:state.count+1,found:false,finished:lo>hi};
}
export const modes=[
 {label:"Understand",title:"Make the concept click.",desc:"Explore how a program behaves, before memorizing the syntax.",color:"#597a6c"},
 {label:"Practice",title:"Turn ideas into skills.",desc:"Work through patterns and guided questions at your own pace.",color:"#ca9850"},
 {label:"Prepare",title:"Connect learning to your goal.",desc:"Choose company targets and build a study plan around available learning.",color:"#4c6c91"}
] as const;
