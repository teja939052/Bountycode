export const navigation = Object.freeze([
 {id:'today',label:'Today',path:'/today'}, {id:'journey',label:'Journey',path:'/journey'}, {id:'practice',label:'Practice',path:'/practice'}, {id:'progress',label:'Progress',path:'/progress'}
]);
export function activeSection(path, routes=navigation){return routes.find(r=>path===r.path||path.startsWith(r.path+'/'))?.id??null;}
export function formatDuration(minutes){if(!Number.isFinite(minutes)||minutes<0)throw new RangeError('Invalid duration');const n=Math.round(minutes);return n<60?`${n} min`:`${Math.floor(n/60)}h${n%60?' '+n%60+'m':''}`;}
export function missionSummary(missions){return {total:missions.length,completed:missions.filter(m=>m.status==='completed').length,remainingMinutes:missions.filter(m=>m.status!=='completed').reduce((a,m)=>a+m.minutes,0)};}
