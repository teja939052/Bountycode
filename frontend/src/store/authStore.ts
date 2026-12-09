import { create } from "zustand";
import { authApi } from "../services/api/auth.ts";
import { API_BASE, setAuthToken } from "../services/api/request.ts";
import { isSupabaseAuth, hasSupabaseSession, getSupabaseAccessToken, syncAppProfile } from "../services/auth/supabaseClient";
import type { AuthUser } from "../services/api/types.ts";

export interface AuthState {
  user: AuthUser | null;
  loading: boolean;
  setAuth: (user: AuthUser, token?: string) => void;
  logout: () => Promise<void>;
  loadUser: () => Promise<void>;
  refreshToken: () => Promise<void>;
}

const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,

  setAuth: (user, token) => {
    set({ user, loading: false });
    if (token) {
      setAuthToken(token);
    }
  },

  logout: async () => {
    try {
      await authApi.logout();
    } catch {
      // cookie may already be gone
    }
    set({ user: null, loading: false });
    setAuthToken(null);
  },

  loadUser: async () => {
    if (isSupabaseAuth || hasSupabaseSession()) {
      try {
        const { user, token } = await syncAppProfile();
        setAuthToken(token);
        set({ user, loading: false });
      } catch {
        setAuthToken(null);
        set({ user: null, loading: false });
      }
      return;
    }
    try {
      const user = await authApi.getMe();
      set({ user: user as AuthUser, loading: false });
    } catch (err) {
      if ((err as Error).message === "Session expired") {
        try {
          await useAuthStore.getState().refreshToken();
          const user = await authApi.getMe();
          set({ user: user as AuthUser, loading: false });
          return;
        } catch {
          // refresh failed, continue to logout
        }
      }
      set({ user: null, loading: false });
    }
  },

  refreshToken: async () => {
    if (isSupabaseAuth || hasSupabaseSession()) {
      const token = await getSupabaseAccessToken(true);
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
      setAuthToken(typeof data.token === "string" ? data.token : null);
    } catch {
      setAuthToken(null);
      set({ user: null, loading: false });
      throw new Error("Session expired");
    }
  },
}));

export default useAuthStore;
export { useAuthStore };
