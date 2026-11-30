import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, Play, CheckCircle, Clock, Target,
  BookOpen, Shield, BarChart3, RefreshCw, Plus
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

type DailyMission = {
  id: string;
  title: string;
  type: "learning" | "practice" | "assessment" | "revision" | "mission";
  skillId?: string;
  skillName?: string;
  estimatedMinutes: number;
  reason: string;
  completed: boolean;
  to?: string;
};

export default function DailyMissionsPage() {
  const navigate = useNavigate();
  const [missions, setMissions] = useState<DailyMission[]>([]);
  const [loading, setLoading] = useState(true);
  const [date, setDate] = useState(new Date().toISOString().split("T")[0]);

  useEffect(() => {
    let cancelled = false;
    const init = async () => {
      try {
        setLoading(true);
        const result = await api.adaptive.getDailyPlan();
        const data = result?.data ?? result ?? {};
        const missionList = data.missions || data.tasks || [];

        const formatted: DailyMission[] = missionList.map((m: any, idx: number) => ({
          id: m.id || `mission-${idx}`,
          title: m.title || m.label || "Learning Task",
          type: m.type || "learning",
          skillId: m.skillId,
          skillName: m.skillName,
          estimatedMinutes: m.estimated_minutes || m.duration || 25,
          reason: m.reason || m.description || "Part of today's plan",
          completed: m.completed || false,
          to: m.to,
        }));

        setMissions(formatted);
      } catch {
        // Use default missions
        setMissions([
          {
            id: "mission-1",
            title: "Variables & Assignment",
            type: "learning",
            skillId: "coding.variables",
            skillName: "Variables & Assignment",
            estimatedMinutes: 25,
            reason: "Foundational skill for programming",
            completed: false,
            to: "/lab/example-variable-state",
          },
          {
            id: "mission-2",
            title: "Two Pointers",
            type: "practice",
            skillId: "dsa.two_pointers",
            skillName: "Two Pointers",
            estimatedMinutes: 25,
            reason: "Core DSA pattern for placement interviews",
            completed: false,
            to: "/lab/example-two-pointers",
          },
          {
            id: "mission-3",
            title: "Percentage Change",
            type: "assessment",
            skillId: "aptitude.percentage_fundamentals",
            skillName: "Percentage Fundamentals",
            estimatedMinutes: 15,
            reason: "Quantitative aptitude for service company OAs",
            completed: false,
            to: "/lab/example-percentage",
          },
        ]);
      } finally {
        setLoading(false);
      }
    };
    init();
    return () => {};
  }, [date]);

  const toggleComplete = (id: string) => {
    setMissions((prev) =>
      prev.map((m) =>
        m.id === id ? { ...m, completed: !m.completed } : m
      )
    );
  };

  const completedCount = missions.filter((m) => m.completed).length;
  const totalMinutes = missions.reduce((sum, m) => sum + m.estimatedMinutes, 0);
  const completedMinutes = missions
    .filter((m) => m.completed)
    .reduce((sum, m) => sum + m.estimatedMinutes, 0);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        <div className="w-10 h-10 rounded-full border-4 border-primary border-t-transparent rounded-full animate-spin mb-4" />
        <p className="text-sm text-text-muted">Loading missions…</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas">
      <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" onClick={() => navigate("/today")}>
            <ArrowLeft size={16} className="mr-2" /> Back to Today
          </Button>
          <div className="flex items-center gap-4">
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              className="text-xs px-2 py-1 rounded-lg border border-border bg-white"
            />
            <span className="text-xs font-bold text-text-muted">
              {completedMinutes}/{totalMinutes} min
            </span>
          </div>
        </div>
      </header>

      <div className="px-6 py-8">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-3xl mx-auto"
        >
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="font-bold text-text-primary text-xl">Today's Missions</h2>
              <p className="text-xs text-text-muted">
                Complete your daily learning objectives
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs font-bold text-text-muted">
                {completedCount}/{missions.length}
              </span>
              <div className="h-6 w-24 bg-surface rounded-full overflow-hidden">
                <div className={`h-full bg-primary transition-all duration-500`} style={{ width: `${missions.length > 0 ? (completedCount / missions.length) * 100 : 0}%` }} />
              </div>
            </div>
          </div>

          {missions.length === 0 ? (
            <Card interactive={false} className="text-center py-12">
              <p className="text-xs text-text-muted">No missions scheduled for today.</p>
              <Button variant="outline" onClick={() => navigate("/roadmap")}>
                Browse roadmap
              </Button>
            </Card>
          ) : (
            <div className="space-y-3">
              {missions.map((mission) => (
                <Card
                  key={mission.id}
                  interactive={true}
                  tone={
                    mission.completed
                      ? "default"
                      : mission.type === "assessment"
                      ? "coral"
                      : mission.type === "practice"
                      ? "primary"
                      : "default"
                  }
                  onClick={() => {
                    if (mission.to) navigate(mission.to);
                    else navigate("/academy");
                  }}
                  className={`cursor-pointer ${mission.completed ? "opacity-75" : "opacity-100"} transition-opacity`}
                >
                  <div className="p-4">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className={`text-[10px] font-bold tracking-wider uppercase ${
                            mission.type === "assessment" ? "text-coral-600" :
                            mission.type === "practice" ? "text-primary-600" :
                            "text-text-muted"
                          }`}>
                            {mission.type.charAt(0).toUpperCase() + mission.type.slice(1)}
                          </span>
                          <span className="text-xs text-text-muted">{mission.estimatedMinutes} min</span>
                        </div>
                        <h4 className="font-bold text-text-primary text-sm mb-1">
                          {mission.title}
                        </h4>
                        {mission.skillName && (
                          <p className="text-xs text-text-muted">{blockSkillName(mission.skillName)}</p>
                        )}
                        <p className="text-xs text-text-muted mt-1">
                          {mission.reason}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`text-[10px] font-bold px-2 py-1 rounded ${
                          mission.completed
                            ? "bg-emerald-500/10 text-emerald-600 border-emerald-500/20"
                            : "bg-surface text-text-muted border border-border"
                        }`}>
                          {mission.completed ? "Done" : "Start"}
                        </span>
                        <Play size={14} className="text-primary" />
                      </div>
                    </div>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  );
}

function blockSkillName(name?: string): string {
  if (!name) return "";
  return name
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
    .join(" ");
}
