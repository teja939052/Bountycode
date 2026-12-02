import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, Play, CheckCircle, Target, Building2,
  Clock, GraduationCap, Briefcase, Star
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

type CompanyBlueprint = {
  id: string;
  name: string;
  logo: string;
  description: string;
  totalSkills: number;
  completedSkills: number;
  readiness: number;
  sections: CompanySection[];
};

type CompanySection = {
  id: string;
  title: string;
  description: string;
  skillCount: number;
  completedCount: number;
  skills: CompanySkill[];
};

type CompanySkill = {
  id: string;
  name: string;
  status: "not_started" | "in_progress" | "completed";
  score: number;
};

export default function CompanyPrepPage() {
  const navigate = useNavigate();
  const [companyId, setCompanyId] = useState<string>("tcs");
  const [company, setCompany] = useState<CompanyBlueprint | null>(null);
  const [blueprints, setBlueprints] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const handleCompanyChange = (id: string) => {
    setCompanyId(id);
  };

  useEffect(() => {
    let cancelled = false;
    const loadBlueprints = async () => {
      try {
        const data = await api.companyPrep.getBlueprints();
        if (!cancelled) setBlueprints(data.blueprints || []);
      } catch (err: any) {
        console.error("Failed to load company blueprints:", err);
      }
    };
    loadBlueprints();

    const loadCompany = async () => {
      try {
        setLoading(true);
        setError("");
        const data = await api.companyPrep.getBlueprint(companyId);
        if (!cancelled) setCompany(data);
      } catch (err: any) {
        setError(err.message || "Failed to load company prep");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    loadCompany();
    return () => { cancelled = true; };
  }, [companyId]);

  return (
    <div className="min-h-screen bg-canvas">
      <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" onClick={() => navigate("/today")}>
            <ArrowLeft size={16} className="mr-2" /> Back to Today
          </Button>
          <div className="flex items-center gap-4">
            <select
              value={companyId}
              onChange={(e) => handleCompanyChange(e.target.value)}
              className="text-xs px-2 py-1 rounded-lg border border-border bg-white text-text-primary focus:outline-none focus:border-primary"
            >
              {blueprints.length > 0 ? (
                blueprints.map((b: any) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))
              ) : (
                <option value={companyId}>{companyId}</option>
              )}
            </select>
          </div>
        </div>
      </header>

      <div className="px-6 py-8">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-6xl mx-auto"
        >
          {loading ? (
            <div className="flex flex-col items-center justify-center min-h-screen">
              <div className="w-10 h-10 rounded-full border-4 border-primary border-t-transparent rounded-full animate-spin mb-4" />
              <p className="text-sm text-text-muted">Loading company prep…</p>
            </div>
          ) : (
            <>
              {/* Company header */}
              <Card interactive={false} className="mb-6">
                <div className="p-6">
                  <div className="flex items-center gap-4 mb-4">
                    <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center text-primary text-xl font-bold">
                      {companyId.toUpperCase()[0]}
                    </div>
                    <div>
                      <h2 className="font-bold text-text-primary text-xl">{company?.name || companyId}</h2>
                      <p className="text-xs text-text-muted">{company?.description || ""}</p>
                    </div>
                    <div className="text-right">
                      <div className="text-3xl font-bold text-text-primary">{company?.readiness || 0}%</div>
                      <p className="text-xs text-text-muted">Readiness</p>
                    </div>
                  </div>
                  <div className="h-2 bg-surface rounded-full overflow-hidden mt-4">
                    <div className={`h-full bg-primary transition-all duration-700 ease-out`} style={{ width: `${company?.readiness || 0}%` }} />
                  </div>
                  <div className="flex items-center gap-4 text-xs text-text-muted mt-3">
                    <span>{company?.completedCount || 0}/{company?.totalSkills || 0} skills</span>
                    <Shield size={14} className="text-primary" />
                    <span>{company?.totalSkills - company?.completedCount || 0} remaining</span>
                  </div>
                </div>
              </Card>

              {/* Company sections */}
              <div className="space-y-6">
                {company?.sections.map((section) => (
                  <Card key={section.id} interactive={false} className="mb-6">
                    <div className="p-6">
                      <div className="flex items-center justify-between mb-4">
                        <div>
                          <h3 className="font-bold text-text-primary text-lg">{section.title}</h3>
                          <p className="text-xs text-text-muted">{section.description}</p>
                        </div>
                        <span className="text-xs font-bold text-text-muted">
                          {section.completedCount}/{section.skillCount}
                        </span>
                      </div>
                      <div className="h-1.5 bg-surface rounded-full overflow-hidden mb-3">
                        <div className={`h-full bg-primary transition-all duration-500`} style={{ width: `${section.skillCount > 0 ? (section.completedCount / section.skillCount) * 100 : 0}%` }} />
                      </div>
                      <div className="grid grid-cols-3 md:grid-cols-6 gap-2">
                        {section.skills.map((skill) => (
                          <button
                            key={skill.id}
                            className={`w-full h-12 rounded-lg border flex flex-col items-center justify-center px-2 py-1 text-xs transition-all ${
                              skill.completed
                                ? "bg-emerald-500/10 border-emerald-400 text-emerald-600"
                                : skill.score > 0
                                ? "bg-primary/10 border-primary/30 text-primary"
                                : "bg-surface border-border text-text-muted"
                            }`}
                          >
                            <span className="font-mono text-sm">{skill.id.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase())}</span>
                            <span className="text-[10px]">{skill.score}%</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            </>
          )}
        </motion.div>
      </div>
    </div>
  );
}

function generateCompanyBlueprint(companyId: string): CompanyBlueprint {
  const skills: CompanySkill[] = [
    { id: "coding.variables", name: "Variables", status: "completed", score: 85 },
    { id: "coding.conditions", name: "Conditions", status: "completed", score: 75 },
    { id: "coding.loops", name: "Loops", status: "in_progress", score: 45 },
    { id: "coding.functions", name: "Functions", status: "not_started", score: 0 },
    { id: "dsa.arrays", name: "Arrays", status: "in_progress", score: 30 },
    { id: "dsa.two_pointers", name: "Two Pointers", status: "not_started", score: 0 },
    { id: "dsa.binary_search", name: "Binary Search", status: "not_started", score: 0 },
    { id: "dsa.hashing", name: "Hashing", status: "not_started", score: 0 },
    { id: "aptitude.percentage_fundamentals", name: "Percentage", status: "planned", score: 0 },
    { id: "aptitude.profit_loss", name: "Profit & Loss", status: "planned", score: 0 },
    { id: "aptitude.work_rate", name: "Work Rate", status: "planned", score: 0 },
    { id: "reasoning.series", name: "Series", status: "planned", score: 0 },
    { id: "reasoning.seating_arrangements", name: "Seating", status: "planned", score: 0 },
    { id: "sql.queries", name: "SQL Queries", status: "planned", score: 0 },
    { id: "sql.inner_join", name: "Inner Join", status: "planned", score: 0 },
  ];

  const sections: CompanySection[] = [
    {
      id: "programming",
      title: "Programming Foundations",
      description: "Core programming concepts for placement",
      skills: skills.filter((s) => s.id.startsWith("coding")),
      skillCount: 4,
      completedCount: 2,
    },
    {
      id: "dsa",
      title: "Data Structures & Algorithms",
      description: "Core DSA patterns for placement interviews",
      skills: skills.filter((s) => s.id.startsWith("dsa")),
      skillCount: 4,
      completedCount: 1,
    },
    {
      id: "aptitude",
      title: "Quantitative Aptitude",
      description: "Numerical reasoning for placement tests",
      skills: skills.filter((s) => s.id.startsWith("aptitude")),
      skillCount: 3,
      completedCount: 0,
    },
    {
      id: "reasoning",
      title: "Logical Reasoning",
      description: "Logical and nonverbal reasoning",
      skills: skills.filter((s) => s.id.startsWith("reasoning")),
      skillCount: 2,
      completedCount: 0,
    },
    {
      id: "sql",
      title: "SQL & Databases",
      description: "Relational database concepts",
      skills: skills.filter((s) => s.id.startsWith("sql")),
      skillCount: 2,
      completedCount: 0,
    },
  ];

  const totalSkills = skills.length;
  const completedCount = skills.filter((s) => s.status === "completed").length;
  const readiness = totalSkills > 0 ? Math.round((completedCount / totalSkills) * 100) : 0;

  return {
    id: companyId,
    name: companyId.toUpperCase(),
    description: `${companyId.toUpperCase()} placement preparation`,
    totalSkills,
    completedCount,
    readiness,
    sections,
  };
}
