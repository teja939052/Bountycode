import { requestWithRetry as request, clearApiCache } from "./request.ts";
import { isSupabaseAuth, hasSupabaseSession, signInWithPassword, signUpWithPassword, syncAppProfile, signOutSupabase, sendPasswordRecovery, changeSupabasePassword } from "../auth/supabaseClient";
import type {
  AuthUser,
  LoginResponse,
  RegisterResponse,
  OnboardingStatus,
  OnboardingData,
} from "./types.ts";

export const authApi = {
  register(
    email: string,
    password: string,
    name: string,
  ): Promise<RegisterResponse> {
    if (isSupabaseAuth) return (async () => {
      const result = await signUpWithPassword(email, password, name);
      if (!result.hasSession) throw new Error("Check your email to verify this account before signing in.");
      return syncAppProfile();
    })();
    return request("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, name }),
      skipAuthRefresh: true,
    });
  },

  login(email: string, password: string): Promise<LoginResponse> {
    if (isSupabaseAuth) return (async () => {
      await signInWithPassword(email, password);
      return syncAppProfile();
    })();
    return request("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
      skipAuthRefresh: true,
    });
  },

  logout(): Promise<void> {
    if (isSupabaseAuth) return signOutSupabase();
    if (hasSupabaseSession()) return signOutSupabase().then(() => request("/api/v1/auth/logout", { method: "POST" })).then(() => undefined);
    return request("/api/v1/auth/logout", { method: "POST" });
  },

  getMe(): Promise<AuthUser> {
    if (isSupabaseAuth || hasSupabaseSession()) return syncAppProfile().then(({ user }) => user);
    return request("/api/v1/auth/me");
  },

  updateProfile(name: string, email: string): Promise<AuthUser> {
    return request("/api/v1/auth/update-profile", {
      method: "POST",
      body: JSON.stringify({ name, email }),
    });
  },

  changePassword(
    currentPassword: string,
    newPassword: string,
  ): Promise<{ message: string }> {
    if (isSupabaseAuth) return (async () => {
      const { user } = await syncAppProfile();
      await signInWithPassword(user.email, currentPassword);
      await changeSupabasePassword(newPassword);
      return { message: "Password changed successfully" };
    })();
    return request("/api/v1/auth/change-password", {
      method: "POST",
      body: JSON.stringify({
        current_password: currentPassword,
        new_password: newPassword,
      }),
    });
  },

  forgotPassword(email: string): Promise<{ message: string }> {
    if (isSupabaseAuth) return sendPasswordRecovery(email).then(() => ({ message: "If an account exists, a recovery link was sent." }));
    return request("/api/v1/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
      skipAuthRefresh: true,
    }, 0);
  },

  resetPassword(
    email: string,
    token: string,
    newPassword: string,
  ): Promise<{ message: string }> {
    if (isSupabaseAuth) return changeSupabasePassword(newPassword).then(() => ({ message: "Password updated" }));
    return request("/api/v1/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ email, token, new_password: newPassword }),
      skipAuthRefresh: true,
    }, 0);
  },

  onboardingStatus(): Promise<OnboardingStatus> {
    return request("/api/v1/auth/onboarding-status");
  },

  onboardingComplete(data: OnboardingData): Promise<{ message: string }> {
    return request("/api/v1/auth/onboarding-complete", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  clearCache(): void {
    clearApiCache();
  },

};
