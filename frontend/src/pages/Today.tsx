import { useState, useEffect } from "react";
import { useNavigate, Link, useSearchParams } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  Flame, ArrowRight, Clock, Briefcase, BarChart3,
  GraduationCap, RefreshCw, Play, CheckCircle2,
  Rocket, Brain, ShieldCheck, Target, Calendar, BookOpen,
  TrendingUp, Activity, Shield, Clock as ClockIcon,
  Target as TargetIcon, Globe, Code2, AlertTriangle,
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card, SectionHeader } from "@/design-system/Card";
import { ReadinessRing } from "@/design-system/Progress";
import api from "@/services/api";

type PlanTask = {
  type?: string; kind?: string; title?: string; description?: string;
  reason?: string; estimated_minutes?: number; question_id?: string;
  to?: string; label?: string; minutes?: number;
  mission_id?: string; language?: string; priority?: string;
};

function taskLabel(t: PlanTask): string {
  return t.title || t.label || "Learning task";
}
function taskReason(t: PlanTask): string {
  if (t.reason) return t.reason;
  if (t.description) return t.description;
  if (t.type === "practice") return "This skill needs more evidence.";
  if (t.type === "review") return "Due for spaced repetition.";
  if (t.type === "repair") return "Repair mission — fix the gap before retesting.";
  if (t.type === "retest") return "Retest to confirm mastery.";
  return "Part of today's personalized plan.";
}
function taskMinutes(t: PlanTask): number {
  return Number(t.estimated_minutes ?? t.minutes ?? 12) || 12;
}

const LANGUAGE_LABELS: Record<string, string> = {
  c: "C",
  cpp: "C++",
  python: "Python",
  java: "Java",
};

const LANGUAGE_ICONS: Record<string, any> = {
  c: Code2,
  cpp: Code2,
  python: Code2,
  java: Code2,
};

export default function Today() {
  const navigate = useNavigate();
  const [readiness, setReadiness] = useState(0);
  const [daysLeft, setDaysLeft] = useState(42);
  const [dailyGoal, setDailyGoal] = useState(60);
  const [plan, setPlan] = useState<PlanTask[]>([]);
  const [skills, setSkills] = useState<Record<string, { score: number; mastery_label?: string }>>({});
  const [loading, setLoading] = useState(true);
  const [targetCompany, setTargetCompany] = useState("TCS");
  const [selectedLanguage, setSelectedLanguage] = useState("python");

  useEffect(() => {
    let cancelled = false;
    const loadToday = async () => {
      try {
        const [todayRaw, skillsRaw, readinessRaw] = await Promise.all([
          api.languagePlanner.getDailyPlan({
            user_id: "current", // Will be replaced with actual user ID from auth
            language: selectedLanguage,
            study_budget_minutes: dailyGoal,
          }).catch(() => null),
          api.adaptive.getSkillAssessment().catch(() => null),
          api.adaptive.getReadinessScore(targetCompany).catch(() => null),
        ]);

        if (cancelled) return;

        // Parse today's plan from language planner
        const p = (todayRaw as any)?.data ?? todayRaw ?? {};
        const tasks: PlanTask[] = [];
        const cm = p.company_mission || p.company_focus;
        if (cm) tasks.push({ ...cm, type: cm.type || "company_mission", title: cm.title || cm.label || "Company preparation" });
        const next = p.next || p.next_action;
        if (next) tasks.push({ ...next, type: next.type || "lesson", title: next.title || next.label || "Next lesson" });
        (p.tasks || []).forEach((t: any) => tasks.push(t));
        setPlan(tasks);

        // Parse skills
        const sp = (skillsRaw as any)?.data ?? skillsRaw ?? {};
        const s = (sp.skills ?? sp.assessment?.skills ?? {}) as Record<string, { score: number; mastery_label?: string }>;
        setSkills(s);

        // Parse readiness
        const r = (readinessRaw as any)?.data ?? readinessRaw ?? {};
        const rScore = r?.score ?? r?.overall_readiness ?? r?.overall ?? 0;
        if (typeof rScore === "number") {
          setReadiness(Math.round(rScore));
        }

        if (targetCompany) {
          setDaysLeft(42);
        }

        setLoading(false);
      } catch (err) {
        setLoading(false);
      }
    };

    loadToday();

    return () => { cancelled = true; };
  }, [targetCompany, selectedLanguage, dailyGoal]);

  const nextTask = plan[0];
  const languageIcon = LANGUAGE_ICONS[selectedLanguage] || Code2;

  return (
    <div className="min-h-screen bg-canvas">
      <AnimatePresence>
        {loading ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex flex-col items-center justify-center min-h-screen"
          >
            <div className="w-12 h-12 rounded-full border-4 border-primary border-t-transparent rounded-full animate-spin mb-4" />
            <p className="text-sm text-text-muted">Loading your journey…</p>
          </motion.div>
        ) : (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
          >
            {/* Header */}
            <div className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-primary-text text-xs font-bold">
                    B
                  </div>
                  <div>
                    <h1 className="font-bold text-text-primary text-sm">BountyCode</h1>
                    <p className="text-xs text-text-muted">Your personalized journey</p>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-2">
                    <languageIcon className="w-5 h-5 text-primary" />
                    <select
                      value={selectedLanguage}
                      onChange={(e) => setSelectedLanguage(e.target.value as "c" | "cpp" | "python" | "java")}
                      className="text-xs bg-surface border border-border rounded px-2 py-1 focus:outline-none"
                    >
                      {Object.entries(LANGUAGE_LABELS).map(([key, label]) => (
                        <option key={key} value={key}>{label}</option>
                      ))}
                    </select>
                  </div>
                  <Button variant="ghost" size="sm" onClick={() => navigate("/profile")}>
                    <Shield size={16} className="mr-2" /> Profile
                  </Button>
                </div>
              </div>
            </div>

            <div className="px-6 py-8">
              {/* Readiness header card */}
              <Card tone="bounty" interactive={false} className="mb-6">
                <div className="p-6">
                  <div className="flex items-center justify-between mb-6">
                    <div>
                      <h2 className="font-bold text-text-primary text-lg">Ready for today's {LANGUAGE_LABELS[selectedLanguage]} adventure?</h2>
                      <p className="text-xs text-text-muted">Target: {targetCompany} · {LANGUAGE_LABELS[selectedLanguage]} track</p>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-bold text-text-primary">{daysLeft}</div>
                      <p className="text-xs text-text-muted">Days left</p>
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-6">
                    <div className="flex-1">
                      <ReadinessRing value={readiness} size={112} label="readiness" />
                    </div>
                    <div className="flex-1">
                      <div className="mb-3">
                        <p className="text-xs font-bold text-text-muted uppercase tracking-wider">Daily goal</p>
                        <div className="text-lg font-bold text-text-primary">{dailyGoal}m</div>
                      </div>
                      <div className="h-2 bg-surface rounded-full overflow-hidden">
                        <div className={`h-full bg-primary transition-all duration-700 ease-out`} style={{ width: `${Math.min(readiness, 100)}%` }} />
                      </div>
                    </div>
                  </div>

                  <div className="mt-6 flex items-center gap-4">
                    <div className="flex items-center gap-2 text-xs text-text-muted">
                      <Activity size={14} className="text-primary" />
                      <span>{Object.keys(skills).length} skills assessed</span>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-text-muted">
                      <TargetIcon size={14} className="text-primary" />
                      <span>Personalized roadmap active</span>
                    </div>
                  </div>
                </div>
              </Card>

              {/* Next recommended mission */}
              <SectionHeader eyebrow="Next Recommended Mission" title={nextTask ? taskLabel(nextTask) : "No tasks scheduled"} />
              <Card interactive={false} tone={nextTask?.type === "company_mission" ? "boss" : "default"} className="mb-6">
                <div className="p-6">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <h3 className="font-bold text-text-primary text-base mb-1">{nextTask ? taskLabel(nextTask) : "Catch up on review"}</h3>
                      <p className="text-xs text-text-muted">{nextTask ? taskReason(nextTask) : "All caught up — explore the academy or take a practice challenge."}</p>
                      <div className="mt-3 flex items-center gap-2 text-xs text-text-muted">
                        <ClockIcon size={14} />
                        <span>{taskMinutes(nextTask)} min</span>
                      </div>
                    </div>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => {
                        if (nextTask?.to) navigate(nextTask.to);
                        else navigate("/academy");
                      }}
                    >
                      <Play size={14} className="mr-2" /> Continue
                    </Button>
                  </div>
                </div>
              </Card>

              {/* Today's missions */}
              <SectionHeader eyebrow="Today's Missions" title="Learning plan" />
              <div className="grid gap-4 mb-8">
                {plan.map((task, i) => (
                  <Card key={i} interactive={true} tone={task.type === "company_mission" ? "boss" : task.type === "repair" ? "boss" : "default"} onClick={() => {
                    if (task.to) navigate(task.to);
                    else if (task.question_id) navigate(`/lesson/${task.question_id}`);
                    else navigate("/academy");
                  }}>
                    <div className="p-4">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-[10px] font-bold tracking-wider uppercase">
                          {task.type?.replace(/_/g, " ").toUpperCase() || "LESSON"}
                        </span>
                        <span className="text-xs text-text-muted">{taskMinutes(task)} min</span>
                        {task.language && task.language !== "shared" && (
                          <span className="text-[10px] font-bold tracking-wider uppercase bg-primary/10 text-primary rounded px-2 py-0.5">
                            {task.language.toUpperCase()}
                          </span>
                        )}
                      </div>
                      <h4 className="font-bold text-text-primary text-sm mb-1">{taskLabel(task)}</h4>
                      <p className="text-xs text-text-muted mb-3">{taskReason(task)}</p>
                      <div className="flex items-center gap-2">
                        <ArrowRight size={14} className="text-primary" />
                        <span className="text-xs font-medium text-text-primary">Start mission</span>
                      </div>
                    </div>
                  </Card>
                ))}
                {plan.length === 0 && (
                  <Card interactive={false} className="text-center py-8">
                    <p className="text-xs text-text-muted">No missions scheduled for today.</p>
                    <Button variant="outline" size="sm" onClick={() => navigate("/academy")}>
                      Browse academy
                    </Button>
                  </Card>
                )}
              </div>

              {/* Skill progress */}
              <SectionHeader eyebrow="Skill Progress" title="Your strengths" />
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
                {Object.entries(skills).slice(0, 6).map(([skillId, info]) => (
                  <Card key={skillId} interactive={false} tone="default" className="p-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-xs font-bold text-text-muted">{skillId.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase())}</p>
                        <div className="h-2 w-full bg-surface rounded-full overflow-hidden mt-1">
                          <div className={`h-full bg-primary transition-all duration-700 ease-out`} style={{ width: `${Math.min(info.score || 0, 100)}%` }} />
                        </div>
                      </div>
                      <div className="text-right">
                        <span className="text-xs font-bold text-text-primary">{info.score || 0}%</span>
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
