import { create } from "zustand";
import {queryClient} from "../services/queryClient";
import { authApi } from "../services/api/auth.ts";
import { API_BASE, setAuthToken, invalidateApiSession } from "../services/api/request.ts";
import { isSupabaseAuth, hasSupabaseSession, getSupabaseAccessToken, syncAppProfile } from "../services/auth/supabaseClient";
import type { AuthUser } from "../services/api/types.ts";

export interface AuthState {
  user: AuthUser | null;
  loading: boolean;
  setAuth: (user: AuthUser, token?: string) => void;
  logout: () => Promise<void>;
  loadUser: () => Promise<void>;
  refreshToken: () => Promise<void>;
  invalidateSession: () => void;
}

let pendingLoad:Promise<void>|null=null;
let authEpoch=0;
const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,

  invalidateSession:()=>{authEpoch++;pendingLoad=null;invalidateApiSession();queryClient.clear();setAuthToken(null);set({user:null,loading:true});},

  setAuth: (user, token) => {
    authEpoch++;pendingLoad=null;invalidateApiSession();queryClient.clear();
    if(token)setAuthToken(token);
    set({user,loading:false});
  },

  logout: async () => {
    authEpoch++;pendingLoad=null;invalidateApiSession();queryClient.clear();
    const pending=authApi.logout();
    // Sign-out may synchronously publish a session change and start hydration.
    authEpoch++;pendingLoad=null;
    setAuthToken(null);
    set({user:null,loading:false});
    try{await pending}catch{/* local state is already cleared */}
  },

  loadUser: () => {
    if(pendingLoad)return pendingLoad;
    const epoch=authEpoch;
    const current=()=>epoch===authEpoch;
    const run=async()=>{
      if(isSupabaseAuth||hasSupabaseSession()){
        try{
          const {user,token}=await syncAppProfile(true);
          if(current()){setAuthToken(token);set({user,loading:false});}
        }catch{
          if(current()){queryClient.clear();setAuthToken(null);set({user:null,loading:false});}
        }
        return;
      }
      try{
        const user=await authApi.getMe();
        if(current())set({user:user as AuthUser,loading:false});
      }catch(err){
        if(!current())return;
        if((err as Error).message==="Session expired"){
          try{
            await useAuthStore.getState().refreshToken();
            if(!current())return;
            const user=await authApi.getMe();
            if(current())set({user:user as AuthUser,loading:false});
            return;
          }catch{/* expired */}
        }
        if(current())set({user:null,loading:false});
      }
    };
    const promise=run().finally(()=>{if(pendingLoad===promise)pendingLoad=null});
    pendingLoad=promise;
    return promise;
  },

  refreshToken: async () => {
    const epoch=authEpoch;
    const current=()=>epoch===authEpoch;
    if (isSupabaseAuth || hasSupabaseSession()) {
      const token = await getSupabaseAccessToken(true);
      if(!current())throw Error("Session changed");
      if (!token) throw new Error("Session expired");
      setAuthToken(token);
      return;
    }
    try {
      const res = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });
      if (!res.ok) throw new Error("Refresh failed");
      const data = await res.json();
      if(!current())throw Error("Session changed");
      setAuthToken(typeof data.token === "string" ? data.token : null);
    } catch {
      if(current()){setAuthToken(null);set({ user: null, loading: false });}
      throw new Error("Session expired");
    }
  },
}));

/** Bind multi-request onboarding to the session that initiated it. */
export function captureOnboardingSession(){
  const epoch=authEpoch;
  const userId=useAuthStore.getState().user?.id;
  if(!userId)throw Error("Sign in before saving your learning profile.");
  function assertCurrent(){
    if(epoch!==authEpoch||useAuthStore.getState().user?.id!==userId)
      throw Error("Session changed; sign in again before continuing.");
  }
  function confirm(){
    assertCurrent();
    useAuthStore.setState(state=>({
      user:state.user?{...state.user,onboarding_completed:true}:null,
    }));
  }
  return {assertCurrent,confirm};
}

export default useAuthStore;
export { useAuthStore };
