import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import useAuthStore from "../store/authStore";

export default function AdminGuard({ children }: { children: ReactNode }) {
  const { user, loading } = useAuthStore();
  if (loading) return <div className="p-10 text-slate-500">Checking admin access…</div>;
  if (!user) return <Navigate to="/login" replace />;
  // Never trust a client flag for security; every backend admin API also
  // requires the server's require_admin dependency.
  if (user.is_admin !== true || user.role !== "admin") {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
}
