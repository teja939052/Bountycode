import {Outlet,useLocation,useNavigate} from 'react-router-dom';
import {WorkspaceShell} from './learning/experience/WorkspaceShell';
import type {Area} from './learning/experience/contracts';
export default function AuthLayout(){
 const location=useLocation(),navigate=useNavigate();
 const path=location.pathname;
 if(path==='/dashboard'||path==='/prepare')return <Outlet/>;
 const area:Area=path.startsWith('/prepare/reference')||path.startsWith('/prepare/practice')||path.startsWith('/practice')||path.startsWith('/question')||path.startsWith('/compiler')?'practice':path.startsWith('/prepare/assessment')||path.startsWith('/mock')||path.startsWith('/interview')||path.startsWith('/company')||path.startsWith('/placement')?'companies':path.startsWith('/gamification')||path.startsWith('/progress')||path.startsWith('/readiness')?'progress':path.startsWith('/settings')||path.startsWith('/profile')?'profile':'journey';
 const focus=path.startsWith('/prepare/reference/')||path.startsWith('/lessons/')||path.startsWith('/prepare/practice/')||path.startsWith('/prepare/assessment/')||path.startsWith('/repair/');
 return <WorkspaceShell area={area} onNavigate={a=>{if(focus&&!window.confirm('Leave this activity? Only server-saved progress is retained.'))return;navigate(a==='today'?'/dashboard':'/prepare?area='+a)}} focus={focus}><Outlet/></WorkspaceShell>
}
