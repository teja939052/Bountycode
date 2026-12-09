import { describe, expect, it } from "vitest";
import { destinationAfterLogin, isOwnerUser } from "./ownerRouting";

describe("owner routing and server-authoritative permissions", () => {
  const owner = { role: "admin", is_admin: true };
  const student = { role: undefined, is_admin: false };

  it("routes verified backend owners to founder console on normal sign-in", () => {
    expect(isOwnerUser(owner)).toBe(true);
    expect(destinationAfterLogin(owner)).toBe("/admin");
  });

  it("keeps students on their dashboard, even if they have a paid plan", () => {
    expect(isOwnerUser({ ...student, plan: "lifetime" } as typeof student & { plan: string })).toBe(false);
    expect(destinationAfterLogin(student)).toBe("/dashboard");
  });

  it("requires both admin fields, never a single client role flag", () => {
    expect(isOwnerUser({ role: "admin", is_admin: false })).toBe(false);
    expect(isOwnerUser({ role: "student", is_admin: true })).toBe(false);
  });

  it("respects safe explicit return destinations and blocks external redirects", () => {
    expect(destinationAfterLogin(owner, "/admin")).toBe("/admin");
    expect(destinationAfterLogin(owner, "/practice")).toBe("/practice");
    expect(destinationAfterLogin(owner, "https://attacker.example")).toBe("/dashboard");
    expect(destinationAfterLogin(student, "/admin")).toBe("/admin"); // guarded by AdminGuard
  });

  it("keeps new registrations in onboarding irrespective of role", () => {
    expect(destinationAfterLogin(owner, undefined, true)).toBe("/onboarding");
  });
});
