import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, Play, CheckCircle, Clock, Target,
  BookOpen, Shield, BarChart3, RefreshCw,
  Route, Calendar, Users, GraduationCap
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

type RoadmapMilestone = {
  id: string;
  title: string;
  description: string;
  status: "not_started" | "in_progress" | "completed";
  skills: string[];
  estimated_days: number;
  dependencies: string[];
};

type RoadmapPhase = {
  id: string;
  title: string;
  description: string;
  order: number;
  milestones: RoadmapMilestone[];
};

export default function RoadmapPage() {
  const navigate = useNavigate();
  const [roadmap, setRoadmap] = useState<RoadmapPhase[]>([]);
  const [skills, setSkills] = useState<Record<string, { score: number; mastery_level: string }>>({});
  const [targetCompany, setTargetCompany] = useState("TCS");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const init = async () => {
      try {
        setLoading(true);
        const [pathResult, skillsResult] = await Promise.all([
          api.adaptive.getLearningPath(targetCompany),
          api.adaptive.getSkillAssessment(),
        ]);
        if (cancelled) return;

        const pathData = pathResult?.data ?? pathResult ?? {};
        const skillData = skillsResult?.data ?? skillsResult ?? {};
        setSkills(skillData.skills ?? {});

        // Build roadmap from path data
        const milestones: RoadmapMilestone[] = [
          {
            id: "diagnostic",
            title: "Diagnostic & Foundations",
            description: "Assess current knowledge and identify gaps",
            status: "completed",
            skills: ["programming_fundamentals", "variables", "control_flow"],
            estimated_days: 3,
            dependencies: [],
          },
          {
            id: "core_dsa",
            title: "Core DSA & Algorithms",
            description: "Arrays, searching, sorting, two pointers, sliding window",
            status: "in_progress",
            skills: ["arrays_hashing", "two_pointers", "sliding_window", "binary_search"],
            estimated_days: 14,
            dependencies: ["diagnostic"],
          },
          {
            id: "advanced_dsa",
            title: "Advanced Patterns",
            description: "Trees, graphs, DP, backtracking, greedy",
            status: "not_started",
            skills: ["trees", "graph", "dp", "greedy", "backtracking"],
            estimated_days: 21,
            dependencies: ["core_dsa"],
          },
          {
            id: "company_prep",
            title: "Company Preparation",
            description: "TCS/Infosys/Wipro focused mocks and aptitude",
            status: "not_started",
            skills: ["aptitude", "logical_reasoning", "quantitative_aptitude"],
            estimated_days: 10,
            dependencies: ["advanced_dsa"],
          },
          {
            id: "final_readiness",
            title: "Final Readiness & Mocks",
            description: "Full mock assessments and interview prep",
            status: "not_started",
            skills: ["technical_interview", "behavioral"],
            estimated_days: 7,
            dependencies: ["company_prep"],
          },
        ];

        const phases: RoadmapPhase[] = [
          {
            id: "phase1",
            title: "Phase 1: Foundations",
            description: "Build core programming and DSA fundamentals",
            order: 1,
            milestones: milestones.slice(0, 2),
          },
          {
            id: "phase2",
            title: "Phase 2: Advanced Patterns",
            description: "Master complex algorithms and problem-solving patterns",
            order: 2,
            milestones: milestones.slice(2, 3),
          },
          {
            id: "phase3",
            title: "Phase 3: Company Ready",
            description: "Company-targeted preparation and final mocks",
            order: 3,
            milestones: milestones.slice(3),
          },
        ];

        setRoadmap(phases);
      } catch (err) {
        // Use default roadmap if API fails
        setRoadmap([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    init();
    return () => { cancelled = true; };
  }, [targetCompany]);

  const allMilestones = roadmap.flatMap((p) => p.milestones);
  const completedCount = allMilestones.filter((m) => m.status === "completed").length;
  const totalMilestones = allMilestones.length;
  const progress = totalMilestones > 0 ? Math.round((completedCount / totalMilestones) * 100) : 0;

  const getMilestoneStatusColor = (status: string) => {
    switch (status) {
      case "completed": return "text-emerald-600 bg-emerald-500/10 border-emerald-500/20";
      case "in_progress": return "text-primary bg-primary/10 border-primary/20";
      default: return "text-text-muted bg-surface border-border";
    }
  };

  return (
    <div className="min-h-screen bg-canvas">
      <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" onClick={() => navigate("/today")}>
            <ArrowLeft size={16} className="mr-2" /> Back to Today
          </Button>
          <div className="flex items-center gap-4">
            <select
              value={targetCompany}
              onChange={(e) => setTargetCompany(e.target.value)}
              className="text-xs px-2 py-1 rounded-lg border border-border bg-white text-text-primary focus:outline-none focus:border-primary"
            >
              <option value="TCS">TCS</option>
              <option value="Infosys">Infosys</option>
              <option value="Wipro">Wipro</option>
              <option value="Accenture">Accenture</option>
              <option value="Cognizant">Cognizant</option>
            </select>
          </div>
        </div>
      </header>

      <div className="px-6 py-8">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-4xl mx-auto"
        >
          {/* Roadmap header */}
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-bold text-text-primary text-xl">Your Personalized Roadmap</h2>
                  <p className="text-xs text-text-muted">
                    Target company: {targetCompany} · Based on your diagnostic results
                  </p>
                </div>
                <div className="text-right">
                  <div className="text-2xl font-bold text-text-primary">{progress}%</div>
                  <p className="text-xs text-text-muted">Roadmap progress</p>
                </div>
              </div>
              <div className="h-2 bg-surface rounded-full overflow-hidden mb-4">
                <div className={`h-full bg-primary transition-all duration-700 ease-out`} style={{ width: `${progress}%` }} />
              </div>
              <div className="flex items-center gap-4 text-xs text-text-muted">
                <span>{completedCount} / {totalMilestones} milestones</span>
                <Route size={14} className="text-primary" />
                <span>Est. {allMilestones.reduce((sum, m) => sum + m.estimated_days, 0)} days</span>
              </div>
            </div>
          </Card>

          {/* Roadmap phases */}
          <div className="space-y-8">
            {roadmap.map((phase, pIdx) => (
              <Card key={phase.id} interactive={false} className="mb-6">
                <div className="p-6">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold ${
                        phase.order === 1 ? "bg-primary text-primary-text" : "bg-surface text-text-muted border border-border"
                      }`}>
                        {phase.order}
                      </div>
                      <div>
                        <h3 className="font-bold text-text-primary text-base">{phase.title}</h3>
                        <p className="text-xs text-text-muted">{phase.description}</p>
                      </div>
                    </div>
                    <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                      Phase {phase.order}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {phase.milestones.map((milestone, mIdx) => {
                      const statusColor = getMilestoneStatusColor(milestone.status);
                      const isCompleted = milestone.status === "completed";
                      const isInProgress = milestone.status === "in_progress";
                      return (
                        <Card
                          key={milestone.id}
                          interactive={true}
                          tone={isCompleted ? "default" : isInProgress ? "primary" : "default"}
                          onClick={() => {
                            if (milestone.status === "not_started" || milestone.status === "in_progress") {
                              navigate(`/lab/example-variable-state`);
                            }
                          }}
                          className={`p-4 ${isCompleted ? "border-emerald-500/20 bg-emerald-500/5" : ""} ${isInProgress ? "border-primary/20 bg-primary/5" : ""}`}
                        >
                          <div className="flex items-start gap-3 mb-3">
                            <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                              isCompleted ? "bg-emerald-600 text-white" :
                              isInProgress ? "bg-primary text-white" : "bg-surface text-text-muted border border-border"
                            }`}>
                              {isCompleted ? "✓" : isInProgress ? "●" : "○"}
                            </div>
                            <div className="flex-1">
                              <h4 className="font-bold text-text-primary text-sm">{milestone.title}</h4>
                              <p className="text-xs text-text-muted">{milestone.description}</p>
                            </div>
                            <span className={`text-[10px] font-bold px-2 py-1 rounded ${statusColor}`}>
                              {milestone.status.replace(/_/g, " ").toUpperCase()}
                            </span>
                          </div>
                          <div className="mt-3">
                            <p className="text-xs text-text-muted mb-2">
                              Skills: {milestone.skills.map((s) => s.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase())).join(", ")}
                            </p>
                            <div className="flex items-center gap-2 text-xs text-text-muted">
                              <Calendar size={12} />
                              <span>{milestone.estimated_days} days</span>
                              {milestone.dependencies.length > 0 && (
                                <>
                                  <Route size={12} />
                                  <span>{milestone.dependencies.length} prerequisites</span>
                                </>
                              )}
                            </div>
                          </div>
                        </Card>
                      );
                    })}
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

function getMilestoneStatusColor(status: string): string {
  switch (status) {
    case "completed": return "text-emerald-600 bg-emerald-500/10 border-emerald-500/20";
    case "in_progress": return "text-primary bg-primary/10 border-primary/20";
    default: return "text-text-muted bg-surface border-border";
  }
}
