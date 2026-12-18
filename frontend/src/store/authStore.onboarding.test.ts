import {beforeEach,describe,expect,it,vi} from "vitest";

vi.mock("../services/queryClient",()=>({queryClient:{clear:vi.fn()}}));
vi.mock("../services/api/auth.ts",()=>({authApi:{logout:vi.fn()}}));
vi.mock("../services/api/request.ts",()=>({API_BASE:"",setAuthToken:vi.fn(),invalidateApiSession:vi.fn()}));
vi.mock("../services/auth/supabaseClient",()=>({
  isSupabaseAuth:false,hasSupabaseSession:()=>false,
  getSupabaseAccessToken:vi.fn(),syncAppProfile:vi.fn(),
}));

import useAuthStore,{captureOnboardingSession} from "./authStore";

const student=(id:string)=>({id,email:id+"@example.test",name:id,plan:"free",onboarding_completed:false});

describe("onboarding session boundary",()=>{
  beforeEach(()=>useAuthStore.getState().invalidateSession());
  it("requires an authenticated student",()=>{
    expect(()=>captureOnboardingSession()).toThrow();
  });
  it("marks only the initiating student after confirmation",()=>{
    useAuthStore.getState().setAuth(student("a"));
    const session=captureOnboardingSession();
    expect(useAuthStore.getState().user?.onboarding_completed).toBe(false);
    session.confirm();
    expect(useAuthStore.getState().user?.onboarding_completed).toBe(true);
  });
  it("rejects a late confirmation after switching student",()=>{
    useAuthStore.getState().setAuth(student("a"));
    const session=captureOnboardingSession();
    useAuthStore.getState().setAuth(student("b"));
    expect(()=>session.confirm()).toThrow("Session changed");
    expect(useAuthStore.getState().user).toEqual(student("b"));
  });
  it("rejects confirmation from a previous session of the same student",()=>{
    useAuthStore.getState().setAuth(student("a"));
    const session=captureOnboardingSession();
    useAuthStore.getState().invalidateSession();
    useAuthStore.getState().setAuth(student("a"));
    expect(()=>session.confirm()).toThrow("Session changed");
    expect(useAuthStore.getState().user?.onboarding_completed).toBe(false);
  });
});
