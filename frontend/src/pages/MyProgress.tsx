import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import api from "../services/api";
import { BarChart3, TrendingUp, Target, AlertCircle, CheckCircle, XCircle, ArrowRight, Flame, Trophy, Globe, Code2 } from "lucide-react";
import AnimatedCard from "../components/motion/AnimatedCard";
import AnimatedNumber from "../components/motion/AnimatedNumber";
import StaggerContainer, { StaggerItem } from "../components/motion/StaggerContainer";
import useReducedMotion from "../hooks/useReducedMotion";

const LANGUAGE_LABELS: Record<string, string> = {
  c: "C",
  cpp: "C++",
  python: "Python",
  java: "Java",
};

const LANGUAGE_COLORS: Record<string, string> = {
  c: "text-blue-600",
  cpp: "text-purple-600",
  python: "text-yellow-600",
  java: "text-orange-600",
};

export default function MyProgress() {
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState([]);
  const [langProgress, setLangProgress] = useState<Record<string, { score: number; mastery_level: string; skills_count: number }>>({});
  const [misconceptions, setMisconceptions] = useState<Record<string, any[]>>({});
  const [loading, setLoading] = useState(true);
  const reduced = useReducedMotion();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [statsData, recentData] = await Promise.all([
        api.questions.getStats().catch(() => null),
        api.getRecentAnswers(10).catch(() => ({ answers: [] })),
      ]);
      setStats(statsData);
      setRecent(recentData.answers || []);

      // Load language-specific progress using canonical skill ID mappings
      // (exact prefix match: "c." not "c" to avoid C matching C++)
      for (const lang of ["c", "cpp", "python", "java"]) {
        try {
          const skills = await api.adaptive.getSkillAssessment().catch(() => null);
          const langSkills = skills?.skills?.filter(
            (s: any) => s.skill_id && s.skill_id.startsWith(lang + ".")
          ) || [];

          // Consume authoritative mastery from backend - do not compute
          // frontend-derived mastery levels. Each skill carries its own
          // mastery_level and mastery_probability from the backend.
          const hasEvidence = langSkills.length > 0;
          const avgProbability = hasEvidence
            ? langSkills.reduce((sum: number, s: any) => sum + (s.mastery_probability || 0), 0) / langSkills.length
            : null;

          setLangProgress((prev) => ({ ...prev, [lang]: {
            score: hasEvidence ? Math.round(avgProbability * 100) : null,
            mastery_level: hasEvidence ? langSkills[0]?.mastery_level || "beginner" : null,
            skills: langSkills.map((s: any) => ({
              skill_id: s.skill_id,
              name: s.name,
              score: s.score,
              mastery_level: s.mastery_level,
            })),
            skills_count: langSkills.length,
            has_evidence: hasEvidence,
          } }));
        } catch {}
      }

      // Load misconceptions
      try {
        const misc = await api.misconception.getMisconceptions().catch(() => null);
        const misconceptionMap: Record<string, any[]> = {};
        for (const lang of ["c", "cpp", "python", "java"]) {
          misconceptionMap[lang] = (misc?.misconceptions || []).filter((m: any) => m.subject === lang);
        }
        setMisconceptions(misconceptionMap);
      } catch {}
    } catch {} finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
      </div>
    );
  }

  const totalAttempted = stats?.total_attempted || 0;
  const weakAreas = stats?.weak_areas || [];
  const strongAreas = stats?.strong_areas || [];
  const topicStats = stats?.topic_stats || [];
  const companyStats = stats?.company_stats || [];

  return (
    <div className="min-h-screen py-12 px-4">
      <div className="max-w-6xl mx-auto">
        <motion.div
          className="mb-8"
          initial={reduced ? {} : { opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="flex items-center gap-3 mb-2">
            <div className="w-12 h-12 bg-indigo-100 rounded-xl flex items-center justify-center">
              <BarChart3 size={24} className="text-indigo-600" />
            </div>
            <div>
              <h1 className="text-3xl font-bold">My Progress</h1>
              <p className="text-brand-secondary">Track your programming language mastery and learning journey</p>
            </div>
          </div>
        </motion.div>

        {/* Overview Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {[
            { value: totalAttempted, label: "Questions Done", color: "text-primary-600", icon: TrendingUp },
            { value: strongAreas.length, label: "Strong Topics", color: "text-green-600", icon: CheckCircle },
            { value: weakAreas.length, label: "Weak Topics", color: "text-orange-600", icon: AlertCircle },
            { value: Object.values(langProgress).filter((p: any) => p?.has_evidence).length, label: "Languages", color: "text-blue-600", icon: Globe },
          ].map((s, i) => (
            <AnimatedCard key={s.label} delay={i * 0.05} className="card text-center">
              <div className="flex items-center justify-center gap-2 mb-1">
                <s.icon size={20} className={s.color} />
                <AnimatedNumber value={s.value} className="text-2xl font-bold" />
              </div>
              <p className="text-sm text-gray-500">{s.label}</p>
            </AnimatedCard>
          ))}
        </div>

        {/* Language Mastery */}
        <AnimatedCard className="card mb-8">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold">Language Mastery</h3>
            <Link to="/journey" className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
              View all tracks <ArrowRight size={14} />
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {["c", "cpp", "python", "java"].map((lang) => {
              const prog = langProgress[lang];
              const hasEvidence = prog?.has_evidence || false;
              const color = LANGUAGE_COLORS[lang] || "text-gray-600";
              const skills = prog?.skills || [];
              return (
                <AnimatedCard key={lang} className="p-4">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <div className={`w-8 h-8 rounded-full bg-${color}/20 flex items-center justify-center`}>
                        <Code2 size={16} className={color} />
                      </div>
                      <span className="font-semibold text-text-primary">{LANGUAGE_LABELS[lang]}</span>
                    </div>
                    <span className="text-xs font-mono {color}">
                      {hasEvidence ? prog.mastery_level : "no evidence"}
                    </span>
                  </div>
                  <div className="h-2 bg-surface-card/50 rounded-full overflow-hidden mb-2">
                    <div className={`h-full bg-gradient-to-r from-${color.split('-')[0]}-500 to-${color.split('-')[0]}-600 h-2 rounded-full`} style={{ width: `${hasEvidence ? Math.min(prog.score, 100) : 0}%` }} />
                  </div>
                  <div className="flex justify-between text-[10px] text-text-muted">
                    <span>{hasEvidence ? prog.score + "% mastery" : "No data"}</span>
                    <span>{prog?.skills_count || 0} skills</span>
                  </div>
                  {hasEvidence && skills.length > 0 && (
                    <div className="mt-2 space-y-1">
                      {skills.map((s: any) => (
                        <div key={s.skill_id} className="flex items-center justify-between text-[10px] text-text-muted">
                          <span className="truncate" title={s.name}>{s.name}</span>
                          <span className="font-mono">{s.mastery_level}</span>
                        </div>
                      ))}
                    </div>
                  )}
                  {!hasEvidence && (
                    <p className="text-[10px] text-text-muted mt-1">Complete the diagnostic to see mastery</p>
                  )}
                </AnimatedCard>
              );
            })}
          </div>
        </AnimatedCard>

        {/* Unresolved Misconceptions */}
        <AnimatedCard className="card mb-8">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold flex items-center gap-2">
              <AlertCircle size={20} className="text-orange-500" />
              Unresolved Misconceptions
            </h3>
            <Link to="/mistake-notebook" className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
              View all <ArrowRight size={14} />
            </Link>
          </div>
          <div className="space-y-3">
            {["c", "cpp", "python", "java"].flatMap((lang) => {
              const langMisc = misconceptions[lang] || [];
              return langMisc.slice(0, 2).map((m) => (
                <div key={`${lang}-${m.misconception_id || m.name}`} className="flex items-center justify-between py-2 border-b border-surface-card/50 last:border-0">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-text-primary truncate">{m.name}</p>
                    <p className="text-[10px] text-text-muted truncate">{m.description || "Review this concept to unlock repair activities"}</p>
                  </div>
                  <span className="text-[10px] font-mono {LANGUAGE_COLORS[lang]} uppercase">{lang.toUpperCase()}</span>
                </div>
              ));
            }).length === 0 ? (
              <p className="text-gray-500 text-sm text-center py-4">No unresolved misconceptions — great work!</p>
            ) : null}
          </div>
        </AnimatedCard>

        {/* Overview Stats (Strong/Weak Areas) */}
        <div className="grid md:grid-cols-2 gap-6 mb-8">
          {/* Strong Areas */}
          <AnimatedCard className="card">
            <h3 className="font-bold mb-4 flex items-center gap-2">
              <CheckCircle size={20} className="text-green-500" />
              Strong Areas
            </h3>
            {strongAreas.length === 0 ? (
              <p className="text-gray-500 text-sm">Answer more questions to see your strengths</p>
            ) : (
              <div className="space-y-3">
                {strongAreas.map((area) => (
                  <div key={area.topic}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-brand-primary">{area.topic}</span>
                      <span className="font-medium text-green-600">{area.avg_score}/10</span>
                    </div>
                    <div className="w-full bg-surface-card/50 rounded-full h-2">
                      <div className="bg-green-500 h-2 rounded-full" style={{ width: `${area.avg_score * 10}%` }} />
                    </div>
                    <p className="text-xs text-gray-500 mt-0.5">{area.count} questions · {area.accuracy}% accuracy</p>
                  </div>
                ))}
              </div>
            )}
          </AnimatedCard>

          {/* Weak Areas */}
          <AnimatedCard className="card">
            <h3 className="font-bold mb-4 flex items-center gap-2">
              <AlertCircle size={20} className="text-orange-500" />
              Areas to Improve
            </h3>
            {weakAreas.length === 0 ? (
              <p className="text-gray-500 text-sm">No weak areas identified yet</p>
            ) : (
              <div className="space-y-3">
                {weakAreas.map((area) => (
                  <div key={area.topic}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-brand-primary">{area.topic}</span>
                      <span className="font-medium text-orange-600">{area.avg_score}/10</span>
                    </div>
                    <div className="w-full bg-surface-card/50 rounded-full h-2">
                      <div className="bg-orange-500 h-2 rounded-full" style={{ width: `${area.avg_score * 10}%` }} />
                    </div>
                    <p className="text-xs text-gray-500 mt-0.5">{area.count} questions · {area.accuracy}% accuracy</p>
                  </div>
                ))}
              </div>
            )}
          </AnimatedCard>
        </div>

        {/* Company Stats */}
        {companyStats.length > 0 && (
          <AnimatedCard className="card mb-8">
            <h3 className="font-bold mb-4 flex items-center gap-2">
              <Target size={20} className="text-blue-500" />
              Performance by Company
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {companyStats.map((cs) => (
                <div key={cs.company} className="bg-surface-base rounded-lg p-3">
                  <p className="font-semibold text-sm">{cs.company}</p>
                  <p className="text-lg font-bold text-primary-600">{cs.avg_score}/10</p>
                  <p className="text-xs text-gray-500">{cs.count} questions</p>
                </div>
              ))}
            </div>
          </AnimatedCard>
        )}

        {/* Recent Answers */}
        {recent.length > 0 && (
          <AnimatedCard className="card mb-8">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold">Recent Answers</h3>
              <Link to="/question-bank" className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
                Practice more <ArrowRight size={14} />
              </Link>
            </div>
            <div className="space-y-2">
              {recent.map((a) => (
                <div key={a.id} className="flex items-center justify-between py-2 border-t border-gray-100 first:border-0">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium truncate">
                      {a.feedback?.substring(0, 60) || "Answer submitted"}
                    </p>
                    <p className="text-xs text-gray-500">
                      {new Date(a.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <span className={`text-sm font-bold ${
                      a.score >= 7 ? "text-green-600" : a.score >= 4 ? "text-yellow-600" : "text-red-600"
                    }`}>
                      {a.score}/10
                    </span>
                    {a.is_correct ? (
                      <CheckCircle size={16} className="text-green-500" />
                    ) : (
                      <XCircle size={16} className="text-red-500" />
                    )}
                  </div>
                </div>
              ))}
            </div>
          </AnimatedCard>
        )}

        {/* CTA */}
        {totalAttempted === 0 && (
          <AnimatedCard className="card text-center py-12">
            <TrendingUp size={48} className="mx-auto text-brand-secondary mb-4" />
            <h3 className="text-xl font-bold mb-2">Start Practicing</h3>
            <p className="text-gray-500 mb-6">Answer questions from the question bank to see your progress here</p>
            <Link
              to="/question-bank"
              className="inline-flex items-center gap-2 bg-primary-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-primary-700 transition-colors"
            >
              Open Question Bank <ArrowRight size={18} />
            </Link>
          </AnimatedCard>
        )}
      </div>
    </div>
  );
}
