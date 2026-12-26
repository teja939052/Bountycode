import { describe, it, expect, vi, beforeEach } from "vitest";

vi.mock("../services/api/auth.ts", () => ({
  authApi: {
    getMe: vi.fn(),
    logout: vi.fn(),
    login: vi.fn(),
  },
}));

import useAuthStore from "./authStore";
import { authApi } from "../services/api/auth.ts";

describe("authStore", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAuthStore.setState({ user: null, loading: true });
  });

  it("starts with null user and loading true", () => {
    const state = useAuthStore.getState();
    expect(state.user).toBeNull();
    expect(state.loading).toBe(true);
  });

  it("setAuth sets user and loading false", () => {
    const user = { id: "1", email: "test@test.com", name: "Test", plan: "free" } as any;
    useAuthStore.getState().setAuth(user);
    expect(useAuthStore.getState().user).toEqual(user);
    expect(useAuthStore.getState().loading).toBe(false);
  });

  it("logout clears user and calls authApi.logout", async () => {
    vi.mocked(authApi.logout).mockResolvedValue(undefined as any);
    useAuthStore.setState({ user: { id: "1" } as any, loading: false });

    await useAuthStore.getState().logout();

    expect(authApi.logout).toHaveBeenCalled();
    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().loading).toBe(false);
  });

  it("logout handles API error gracefully", async () => {
    vi.mocked(authApi.logout).mockRejectedValue(new Error("Network error"));
    useAuthStore.setState({ user: { id: "1" } as any, loading: false });

    await useAuthStore.getState().logout();

    expect(useAuthStore.getState().user).toBeNull();
  });

  it("loadUser sets user on success", async () => {
    const mockUser = { id: "1", email: "test@test.com", name: "Test User", plan: "free" };
    vi.mocked(authApi.getMe).mockResolvedValue(mockUser as any);

    await useAuthStore.getState().loadUser();

    expect(useAuthStore.getState().user).toEqual(mockUser);
    expect(useAuthStore.getState().loading).toBe(false);
  });

  it("loadUser clears user on failure", async () => {
    vi.mocked(authApi.getMe).mockRejectedValue(new Error("Unauthorized"));

    await useAuthStore.getState().loadUser();

    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().loading).toBe(false);
  });

  it("keeps the signed-in student during a network outage for online recovery", async () => {
    const existing = { id: "1", email: "test@test.com", name: "Test User", plan: "free" };
    useAuthStore.setState({ user: existing as any, loading: false });
    const error = Object.assign(new Error("Cannot reach the API server"), { status: 0 });
    vi.mocked(authApi.getMe).mockRejectedValue(error);

    await useAuthStore.getState().loadUser();

    expect(useAuthStore.getState().user).toEqual(existing);
    expect(useAuthStore.getState().loading).toBe(false);
  });

  it("refreshToken rejects and clears user on failure", async () => {
    vi.spyOn(global, "fetch").mockResolvedValue({
      ok: false,
    } as Response);

    await expect(useAuthStore.getState().refreshToken()).rejects.toThrow("Session expired");
    expect(useAuthStore.getState().user).toBeNull();
  });
});

it("coalesces simultaneous initial session restoration",async()=>{
 vi.clearAllMocks();useAuthStore.setState({user:null,loading:true});
 vi.mocked(authApi.getMe).mockResolvedValue({id:"one",name:"One",email:"one@example.com",plan:"free"});
 await Promise.all([useAuthStore.getState().loadUser(),useAuthStore.getState().loadUser()]);
 expect(authApi.getMe).toHaveBeenCalledTimes(1);
 expect(useAuthStore.getState().user?.id).toBe("one");
});
