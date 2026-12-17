export type GuestPollProfile = {polls:number;yields:number;pollMs:number;yieldMs:number};
export function driveGuest(poll:()=>Promise<boolean>,shouldStop:()=>boolean,yieldTask:()=>Promise<void>,now:()=>number,options?:{batch?:number;budgetMs?:number;report?:(profile:GuestPollProfile)=>void}):Promise<void>;
