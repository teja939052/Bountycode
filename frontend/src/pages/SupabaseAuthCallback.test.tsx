import {StrictMode} from "react";
import {MemoryRouter, Route, Routes} from "react-router-dom";
import {act, cleanup, fireEvent, render, screen} from "@testing-library/react";
import {afterEach, beforeEach, expect, it, vi} from "vitest";
import SupabaseAuthCallback from "./SupabaseAuthCallback";

const auth = vi.hoisted(() => ({
  finishAuthRedirect:vi.fn(), syncAppProfile:vi.fn(), prepareAuthBackend:vi.fn(),
  hasSupabaseSession:vi.fn(), setAuth:vi.fn()
}));
vi.mock("../services/auth/supabaseClient",()=>auth);
vi.mock("../store/authStore",()=>({default:(select: (s: typeof auth)=>unknown)=>select(auth)}));

function openCallback() {
  return render(<StrictMode><MemoryRouter initialEntries={[window.location.pathname + window.location.search]}>
    <Routes>
      <Route path="/auth/callback" element={<SupabaseAuthCallback/>}/>
      <Route path="/dashboard" element={<div>Student dashboard</div>}/>
      <Route path="/reset-password" element={<div>Reset password</div>}/>
      <Route path="/auth/link-account" element={<div>Link account</div>}/>
    </Routes>
  </MemoryRouter></StrictMode>);
}
beforeEach(()=>{
  vi.resetAllMocks();
  window.history.replaceState({}, "", "/auth/callback?code=single-use");
  auth.finishAuthRedirect.mockResolvedValue({recovery:false});
  auth.syncAppProfile.mockResolvedValue({user:{id:"student"},token:"verified"});
});
afterEach(()=>{cleanup(); vi.useRealTimers(); window.history.replaceState({}, "", "/");});

it("lets a learner use the compiler during an outage and retry without Google",async()=>{
  vi.useFakeTimers();
  let rejectLookup!: (reason:Error)=>void;
  auth.syncAppProfile.mockImplementationOnce(()=>new Promise((_,reject)=>{rejectLookup=reject;}));
  await act(async()=>{openCallback();});
  await act(async()=>{await vi.advanceTimersByTimeAsync(3500);});
  const compiler=screen.getByRole("link",{name:/open the compiler/i});
  expect(compiler.getAttribute("href")).toBe("/compiler");
  expect(compiler.getAttribute("target")).toBe("_blank");
  expect(auth.setAuth).not.toHaveBeenCalled();
  await act(async()=>{rejectLookup(Error("Connection timed out"));});
  expect(screen.getByRole("alert").textContent).toContain("timed out");
  await act(async()=>{fireEvent.click(screen.getByRole("button",{name:"Retry connecting"}));});
  expect(screen.getByText("Student dashboard")).toBeTruthy();
  expect(auth.finishAuthRedirect).toHaveBeenCalledTimes(1);
  expect(auth.syncAppProfile).toHaveBeenCalledTimes(2);
});

it("uses verified restoration after one PKCE exchange and resumes a slow profile after reload", async()=>{
  let resolveOld!: (value:unknown)=>void;
  auth.syncAppProfile.mockImplementationOnce(()=>new Promise(resolve=>{resolveOld=resolve;}));
  const page=openCallback();
  await screen.findByText("Your sign-in is verified");
  expect(window.location.search).toBe("");
  expect(auth.setAuth).not.toHaveBeenCalled();
  page.unmount();
  auth.hasSupabaseSession.mockReturnValue(true);
  openCallback();
  await screen.findByText("Student dashboard");
  resolveOld({user:{id:"stale"},token:"stale"});
  await Promise.resolve();
  expect(auth.finishAuthRedirect).toHaveBeenCalledTimes(1);
  expect(auth.syncAppProfile.mock.calls).toEqual([[true],[true]]);
  expect(auth.setAuth).toHaveBeenCalledExactlyOnceWith({id:"student"},"verified");
});

it("still requires account linking before publishing an app session",async()=>{
  auth.syncAppProfile.mockRejectedValueOnce(Error("LEGACY_CLAIM_REQUIRED"));
  openCallback();
  await screen.findByText("Link account");
  expect(auth.setAuth).not.toHaveBeenCalled();
});

it("keeps recovery separate from profile restoration",async()=>{
  auth.finishAuthRedirect.mockResolvedValue({recovery:true});
  openCallback();
  await screen.findByText("Reset password");
  expect(auth.syncAppProfile).not.toHaveBeenCalled();
  expect(auth.setAuth).not.toHaveBeenCalled();
});
