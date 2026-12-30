import { useEffect, useRef, type MouseEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { gsap } from "gsap";
import {
  ArrowLeft, BookOpen, CalendarDays, Code2, Building2, BarChart3,
  Settings2, ClipboardCheck, MessagesSquare, Trophy, BookOpenCheck,
} from "lucide-react";
import "./workspace.css";
import type { Area } from "./contracts";

// Revision uses the existing Mistake Notebook route; it is not an additional
// ExperiencePort area until an authoritative review contract is connected.
export type WorkspaceArea = Area | "revision";

const nav = [
  { id: "today", label: "Today", icon: CalendarDays },
  { id: "journey", label: "Journey", icon: BookOpen },
  { id: "practice", label: "Practice", icon: Code2 },
  { id: "revision", label: "Revision", icon: BookOpenCheck },
  { id: "companies", label: "Placements", icon: Building2 },
  { id: "progress", label: "Progress", icon: BarChart3 },
] as const;
const secondary = [
  { id: "companies", label: "Company tracks" },
  { id: "assessments", label: "Assessments" },
  { id: "interview", label: "Interviews" },
] as const;

export function WorkspaceShell({ area, onNavigate, children, focus = false }: {
  area: WorkspaceArea;
  onNavigate: (a: Area) => void;
  children: ReactNode;
  focus?: boolean;
}) {
  const root = useRef<HTMLDivElement>(null);
  const placement = area === "companies" || area === "assessments" || area === "interview";
  const active = placement ? "companies" : area;
  const label = area === "profile" ? "Study preferences"
    : area === "assessments" ? "Assessments"
      : area === "interview" ? "Interviews"
        : nav.find(n => n.id === area)?.label;
  useEffect(() => {
    if (!root.current || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => {
      gsap.fromTo("[data-workspace-intro]", { y: 5, opacity: .85 }, { y: 0, opacity: 1, duration: .22, ease: "power2.out", clearProps: "transform,opacity" });
    }, root.current);
    return () => ctx.revert();
  }, [area]);

  const guardLeaving = (event: MouseEvent<HTMLAnchorElement>) => {
    if (focus && !window.confirm("Leave this activity? Only server-saved progress is retained.")) event.preventDefault();
  };
  const renderMainNav = (mobile: boolean) => nav.map(n => {
    const Icon = n.icon;
    const selected = active === n.id;
    const className = mobile
      ? `flex min-h-[64px] min-w-0 flex-col items-center justify-center gap-1 text-[11px] ${selected ? "font-semibold text-[#146b43]" : "text-slate-600"}`
      : `mb-1 flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left text-sm transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-emerald-700 ${selected ? "bg-[#eaf4ec] font-semibold text-[#146b43]" : "text-slate-700 hover:bg-[#f4f7f4]"}`;
    const content = <><Icon size={mobile ? 20 : 19} aria-hidden />{n.label}</>;
    if (n.id === "revision") {
      return <Link key={n.id} to="/mistake-notebook" onClick={guardLeaving} aria-current={selected ? "page" : undefined} className={className}>{content}</Link>;
    }
    return <button key={n.id} aria-current={selected ? "page" : undefined} onClick={() => onNavigate(n.id)} className={className}>{content}</button>;
  });
  const returnArea = area === "practice" || area === "revision" || area === "assessments" || area === "interview" ? area : "journey";
  const returnLabel = returnArea === "revision" ? "revision" : returnArea === "interview" ? "interviews" : returnArea;
  const returnClass = "inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium text-emerald-800";
  const returnContent = <><ArrowLeft size={16} aria-hidden /> Return to {returnLabel}</>;

  return (
    <div ref={root} className="bc-workspace min-h-screen bg-white text-[#17231c]">
      <a href="#workspace-main" className="sr-only focus:not-sr-only">Skip to content</a>
      <div className="mx-auto flex min-h-screen max-w-[1600px]">
        {!focus && <aside className="hidden w-56 shrink-0 border-r border-[#e1e7e2] bg-white px-4 py-7 lg:block">
          <div className="sticky top-7">
            <div className="mb-10 px-3 text-xl font-semibold tracking-tight text-[#146b43]">BountyCode<span className="text-[#17231c]">.</span></div>
            <nav aria-label="Main workspace">{renderMainNav(false)}</nav>
            <div className="mt-8 border-t border-[#e1e7e2] pt-4">
              <button onClick={() => onNavigate("profile")} aria-current={area === "profile" ? "page" : undefined} className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm hover:bg-[#f4f7f4]"><Settings2 size={19} aria-hidden />Study preferences</button>
              <Link to="/gamification" className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm hover:bg-[#f4f7f4]"><Trophy size={19} aria-hidden />Achievements</Link>
            </div>
          </div>
        </aside>}
        <div className="min-w-0 flex-1">
          <header className="sticky top-0 z-20 border-b border-[#e1e7e2] bg-white px-4 py-3 sm:px-6">
            <div className="flex items-center justify-between gap-3">
              {focus ? returnArea === "revision"
                ? <Link to="/mistake-notebook" onClick={guardLeaving} className={returnClass}>{returnContent}</Link>
                : returnArea === "interview"
                  ? <Link to="/interview" onClick={guardLeaving} className={returnClass}>{returnContent}</Link>
                  : <button onClick={() => onNavigate(returnArea)} className={returnClass}>{returnContent}</button>
                : <span className="text-sm font-medium">{label}</span>}
              <button className="rounded-lg p-2 text-slate-600 hover:bg-[#f4f7f4] lg:hidden" aria-label="Study preferences" onClick={() => onNavigate("profile")}><Settings2 size={19} aria-hidden /></button>
            </div>
            {placement && !focus && <nav aria-label="Placement tools" className="mt-3 flex gap-2 overflow-x-auto">
              {secondary.map(n => {
                const selected = area === n.id;
                const className = `inline-flex items-center gap-1 whitespace-nowrap rounded-md px-3 py-2 text-sm ${selected ? "bg-[#eaf4ec] font-semibold text-[#146b43]" : "text-slate-600 hover:bg-[#f4f7f4]"}`;
                if (n.id === "interview") return <Link key={n.id} to="/interview" aria-current={selected ? "page" : undefined} className={className}><MessagesSquare size={15} aria-hidden />{n.label}</Link>;
                return <button key={n.id} aria-current={selected ? "page" : undefined} className={className} onClick={() => onNavigate(n.id)}>{n.id === "assessments" && <ClipboardCheck size={15} aria-hidden />}{n.label}</button>;
              })}
            </nav>}
          </header>
          <main id="workspace-main" tabIndex={-1} className="mx-auto max-w-[1280px] p-4 pb-24 sm:px-7 sm:pt-7 lg:p-9">{children}</main>
        </div>
      </div>
      {!focus && <nav aria-label="Mobile workspace" className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-6 border-t border-[#e1e7e2] bg-white pb-[env(safe-area-inset-bottom)] lg:hidden">{renderMainNav(true)}</nav>}
    </div>
  );
}
export function Heading({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) { return <header data-workspace-intro className="mb-7"><p className="mb-2 text-xs font-bold uppercase tracking-[.16em] text-[#155b43]">{eyebrow}</p><h1 className="text-3xl font-bold tracking-tight sm:text-4xl">{title}</h1><p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-700">{description}</p></header>; }
export const panel = 'rounded-2xl border border-[#dce5de] bg-white p-4 sm:p-5';
export const primary = 'rounded-xl bg-[#155b43] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#114a37] disabled:bg-slate-200 disabled:text-slate-600';
