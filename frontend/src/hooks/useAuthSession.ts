import {useEffect} from "react";
import useAuthStore from "../store/authStore";
import {isSupabaseGoogle} from "../services/auth/supabaseClient";

/** Same identity lifecycle for the application and the standalone compiler. */
export function useAuthSession() {
  const loadUser = useAuthStore(state => state.loadUser);
  useEffect(() => {
    // OAuth/recovery callbacks must process their tokens before hydration.
    if (window.location.pathname !== "/auth/callback") void loadUser();
    if (!isSupabaseGoogle) return;
    const handleSession = (event: Event) => {
      if (window.location.pathname === "/auth/callback") return;
      const detail = (event as CustomEvent).detail;
      if (detail?.identityChanged) useAuthStore.getState().invalidateSession();
      if (detail?.signedOut) {
        useAuthStore.setState({user:null, loading:false});
        return;
      }
      void loadUser();
    };
    window.addEventListener("bounty-auth-session", handleSession);
    return () => window.removeEventListener("bounty-auth-session", handleSession);
  }, [loadUser]);
}
