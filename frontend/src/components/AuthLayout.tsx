import { Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";
import { WorkspaceShell, type WorkspaceArea } from "./learning/experience/WorkspaceShell";
import type { Area } from "./learning/experience/contracts";

const matches = (path: string, prefix: string) => path === prefix || path.startsWith(`${prefix}/`);
const matchesAny = (path: string, prefixes: string[]) => prefixes.some(prefix => matches(path, prefix));

/** Match routes already registered in App.tsx to their workspace navigation area. */
export function workspaceAreaForPath(path: string): WorkspaceArea {
  if (matchesAny(path, ["/dashboard", "/home", "/hub"])) return "today";
  if (matchesAny(path, ["/prepare/assessment", "/mock-oa", "/ct-diagnostic"])) return "assessments";
  if (matchesAny(path, ["/interview", "/interview-booking", "/interview-replay"])) return "interview";
  if (matchesAny(path, ["/mistake-notebook", "/repair"])) return "revision";
  if (matchesAny(path, ["/question-bank/progress", "/gamification", "/progress", "/readiness", "/history"])) return "progress";
  if (matchesAny(path, ["/settings", "/profile"])) return "profile";
  if (matchesAny(path, ["/company-prep", "/company-tracks", "/placement-drives", "/placement-calendar", "/indian-placement", "/career", "/career-profile", "/resume", "/resume-studio", "/resume-ats", "/ats", "/cover-letter", "/applications", "/alumni-experiences"])) return "companies";
  if (matchesAny(path, ["/prepare/reference", "/prepare/practice", "/practice", "/question", "/question-bank", "/compiler", "/coding", "/aptitude", "/daily-drill", "/problem-of-the-day", "/problems", "/solve", "/playground", "/sql-practice", "/dsa-visualizer", "/visualize", "/learn/code-workspace", "/learn/sql-workspace", "/learn/debug-challenge"])) return "practice";
  return "journey";
}

export function workspaceDestination(area: Area): string {
  if (area === "today") return "/dashboard";
  // The adaptive interview ExperiencePort is not connected. Use the registered,
  // existing interview experience rather than the unavailable prepare screen.
  if (area === "interview") return "/interview";
  return `/prepare?area=${area}`;
}

export default function AuthLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const path = location.pathname;
  if (path === "/prepare" && new URLSearchParams(location.search).get("area") === "interview") {
    return <Navigate to="/interview" replace />;
  }
  if (path === "/dashboard" || path === "/prepare") return <Outlet />;
  const area = workspaceAreaForPath(path);
  const focus = ["/prepare/reference/", "/lessons/", "/prepare/practice/", "/prepare/assessment/", "/repair/", "/interview/"].some(prefix => path.startsWith(prefix));
  return (
    <WorkspaceShell
      area={area}
      onNavigate={target => {
        if (focus && !window.confirm("Leave this activity? Only server-saved progress is retained.")) return;
        navigate(workspaceDestination(target));
      }}
      focus={focus}
    >
      <Outlet />
    </WorkspaceShell>
  );
}
