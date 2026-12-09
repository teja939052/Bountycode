import type { AuthUser } from "../services/api/types";
import { safeReturnTo } from "./returnTo";

/** Only server-issued role and admin flag together authorize founder navigation. */
export function isOwnerUser(user: Pick<AuthUser, "role" | "is_admin"> | null | undefined): boolean {
  return user?.is_admin === true && user?.role === "admin";
}

export function destinationAfterLogin(
  user: Pick<AuthUser, "role" | "is_admin">,
  explicitReturnTo?: unknown,
  registering = false,
): string {
  if (registering) return "/onboarding";
  if (typeof explicitReturnTo === "string") return safeReturnTo(explicitReturnTo);
  return isOwnerUser(user) ? "/admin" : "/dashboard";
}
