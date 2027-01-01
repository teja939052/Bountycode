import {act, cleanup, renderHook} from "@testing-library/react";
import {afterEach, beforeEach, expect, it, vi} from "vitest";
import {useAuthSession} from "./useAuthSession";
import useAuthStore from "../store/authStore";

vi.mock("../services/auth/supabaseClient", () => ({isSupabaseGoogle:true}));
const original = useAuthStore.getState();
const load = vi.fn(async () => {});
const invalidate = vi.fn();
beforeEach(() => {
  window.history.replaceState({}, "", "/compiler/python");
  useAuthStore.setState({user:null, loading:true, loadUser:load, invalidateSession:invalidate});
});
afterEach(() => {
  cleanup();
  useAuthStore.setState(original, true);
  window.history.replaceState({}, "", "/");
  vi.clearAllMocks();
});
it("hydrates direct entry and rehydrates identity changes without duplicate sign-out loads", () => {
  const view = renderHook(() => useAuthSession());
  expect(load).toHaveBeenCalledTimes(1);
  act(() => window.dispatchEvent(new CustomEvent("bounty-auth-session", {detail:{identityChanged:true}})));
  expect(invalidate).toHaveBeenCalledTimes(1);
  expect(load).toHaveBeenCalledTimes(2);
  act(() => window.dispatchEvent(new CustomEvent("bounty-auth-session", {detail:{identityChanged:true, signedOut:true}})));
  expect(load).toHaveBeenCalledTimes(2);
  expect(useAuthStore.getState()).toMatchObject({user:null,loading:false});
  view.unmount();
  window.dispatchEvent(new CustomEvent("bounty-auth-session", {detail:{identityChanged:true}}));
  expect(invalidate).toHaveBeenCalledTimes(2);
});
it("leaves callback token processing to the callback route", () => {
  window.history.replaceState({}, "", "/auth/callback");
  renderHook(() => useAuthSession());
  window.dispatchEvent(new CustomEvent("bounty-auth-session", {detail:{identityChanged:true}}));
  expect(load).not.toHaveBeenCalled();
  expect(invalidate).not.toHaveBeenCalled();
});
