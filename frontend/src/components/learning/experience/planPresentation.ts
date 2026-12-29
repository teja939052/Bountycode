/** View-only projection of the server budget; no scheduling or mastery decisions. */
export function budgetSegments(budget:number,accounted:number,scheduled:number){
  const finite=(value:number)=>Number.isFinite(value)?Math.max(0,value):0;
  const available=finite(budget),done=finite(accounted),planned=finite(scheduled);
  if(!available)return {accounted:0,scheduled:0,unallocated:0,overflow:done+planned};
  const a=Math.min(available,done),s=Math.min(available-a,planned);
  return {accounted:100*a/available,scheduled:100*s/available,unallocated:100*(available-a-s)/available,overflow:Math.max(0,done+planned-available)};
}
