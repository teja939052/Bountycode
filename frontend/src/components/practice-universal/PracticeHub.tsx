/**
 * Practice Hub - Session 2
 * 
 * Universal question discovery experience with subject/topic navigation,
 * search, filtering, pagination, and personalized recommendations.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { Search, Clock, BookOpen, Bot, Sparkles, ArrowRight, Play, RotateCcw } from "lucide-react";
import api from "@/services/api";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";

const SUBJECTS = [
  { id: "coding", label: "Programming", color: "text-brand-primary", count: 0 },
  { id: "dsa", label: "DSA & Algorithms", color: "text-brand-secondary", count: 0 },
  { id: "aptitude", label: "Quantitative Aptitude", color: "text-brand-coral", count: 0 },
  { id: "reasoning", label: "Logical Reasoning", color: "text-brand-purple", count: 0 },
  { id: "verbal", label: "Verbal Ability", color: "text-brand-green", count: 0 },
  { id: "sql", label: "SQL & Databases", color: "text-brand-blue", count: 0 },
  { id: "os", label: "Operating Systems", color: "text-brand-orange", count: 0 },
  { id: "networks", label: "Computer Networks", color: "text-brand-teal", count: 0 },
  { id: "pseudocode", label: "Pseudocode", color: "text-brand-indigo", count: 0 },
];

const DIFFICULTIES = [
  { id: "beginner", label: "Beginner", color: "text-brand-green bg-brand-green/10 border border-brand-green/20" },
  { id: "intermediate", label: "Intermediate", color: "text-brand-secondary bg-brand-secondary/10 border border-brand-secondary/20" },
  { id: "advanced", label: "Advanced", color: "text-brand-coral bg-brand-coral/10 border border-brand-coral/20" },
  { id: "placement", label: "Placement", color: "text-brand-purple bg-brand-purple/10 border border-brand-purple/20" },
];

function getDifficultyColor(difficulty?: string) {
  switch (difficulty) {
    case "beginner": return "text-brand-green";
    case "intermediate": return "text-brand-secondary";
    case "advanced": return "text-brand-coral";
    case "placement": return "text-brand-purple";
    default: return "text-brand-muted";
  }
}

function QuestionCard({ q }: { q: any }) {
  return (
    <Card
      key={q.id}
      interactive={true}
      tone="default"
      className="hover:border-brand-primary/30 transition-colors cursor-pointer group"
      onClick={() => { /* Navigate to practice workspace */ }}
    >
      <div className="p-4">
        <div className="flex items-start justify-between gap-2 mb-3">
          <div className="flex-1">
            <div className="flex items-center gap-1.5 mb-1">
              <span className={`text-[10px] font-bold ${getDifficultyColor(q.difficulty)}`}>
                {q.difficulty}
              </span>
              <span className="text-[10px] font-mono text-brand-muted">{q.subject}</span>
            </div>
            <h4 className="font-bold text-text-primary text-sm">{q.title || "Untitled Problem"}</h4>
            <p className="text-xs text-brand-muted line-clamp-2 mt-1">
              {q.question?.slice(0, 120) || "No description available"}
            </p>
          </div>
          <span className={`text-xs font-bold ${q.tags?.includes("company") ? "text-brand-purple" : "text-brand-secondary"}`}>
            {q.tags?.[0] || "Practice"}
          </span>
        </div>
        <div className="flex items-center justify-between pt-3 border-t border-brand-primary/5">
          <div className="flex items-center gap-1 text-[10px] text-brand-muted">
            <Clock size={12} />
            <span>{q.estimatedMinutes ?? 15} min</span>
          </div>
          <Button variant="primary" size="sm" onClick={() => { /* Navigate to solve */ }}>
            <ArrowRight size={12} />
          </Button>
        </div>
      </div>
    </Card>
  );
}

export default function PracticeHub() {
  const reduced = useReducedMotion();
  const [subject, setSubject] = useState<string>("coding");
  const [difficulty, setDifficulty] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [questions, setQuestions] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [recommended, setRecommended] = useState<any[]>([]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      try {
        const data = await api.questions.browse({
          subject,
          difficulty: difficulty !== "all" ? difficulty : undefined,
          search: searchQuery || undefined,
          page,
          limit: 10,
        });
        if (!cancelled) {
          setQuestions((prev) => (page === 1 ? data.questions || [] : [...prev, ...(data.questions || [])]));
          setHasMore(Boolean(data.hasMore));
        }
      } catch (err) {
        console.error(err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => { cancelled = true; };
  }, [subject, difficulty, searchQuery, page]);

  useEffect(() => {
    let cancelled = false;
    const loadRecommended = async () => {
      try {
        const data = await api.questions.recommended();
        if (!cancelled) setRecommended(data.questions || []);
      } catch (err) {
        console.error(err);
      }
    };
    loadRecommended();
    return () => { cancelled = true; };
  }, []);

  const loadMore = useCallback(() => {
    if (!loading && hasMore) setPage((p) => p + 1);
  }, [loading, hasMore]);

  const filteredQuestions = useMemo(() => {
    return questions.filter((q) => {
      const matchesSearch = searchQuery
        ? (q.title || q.question || "").toLowerCase().includes(searchQuery.toLowerCase())
        : true;
      const matchesDifficulty = difficulty === "all" || q.difficulty === difficulty;
      return matchesSearch && matchesDifficulty;
    });
  }, [questions, searchQuery, difficulty]);

  return (
    <div className="min-h-screen bg-canvas py-6 px-4 md:px-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-text-primary mb-1">Practice Hub</h1>
            <p className="text-sm text-text-muted">
              Discover, filter, and practice questions across all placement subjects
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" onClick={() => {}}>
              <Sparkles size={14} className="mr-2" />
              Personalized
            </Button>
            <Button variant="primary" size="sm" onClick={() => {}}>
              <Play size={14} className="mr-2" />
              Start Practice
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 mb-6">
          <div className="flex-1 min-w-[200px]">
            <div className="relative">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-brand-muted" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search questions..."
                className="w-full px-4 py-2.5 rounded-xl border border-brand-primary/15 bg-brand-bg focus:outline-none focus:border-brand-primary text-sm"
              />
            </div>
          </div>
          <select
            value={subject}
            onChange={(e) => { setSubject(e.target.value); setPage(1); setQuestions([]); }}
            className="px-3 py-2.5 rounded-xl border border-brand-primary/15 bg-brand-bg text-sm text-text-primary focus:outline-none focus:border-brand-primary"
          >
            {SUBJECTS.map((s) => (
              <option key={s.id} value={s.id}>{s.label}</option>
            ))}
          </select>
          <select
            value={difficulty}
            onChange={(e) => { setDifficulty(e.target.value); setPage(1); setQuestions([]); }}
            className="px-3 py-2.5 rounded-xl border border-brand-primary/15 bg-brand-bg text-sm text-text-primary focus:outline-none focus:border-brand-primary"
          >
            <option value="all">All Difficulties</option>
            {DIFFICULTIES.map((d) => (
              <option key={d.id} value={d.id}>{d.label}</option>
            ))}
          </select>
          <Button variant="outline" size="sm" onClick={() => { setPage(1); setQuestions([]); loadMore(); }}>
            <RotateCcw size={14} className="mr-2" />
            Refresh
          </Button>
        </div>

        {recommended.length > 0 && (
          <div className="mb-6">
            <h3 className="text-sm font-bold text-text-primary mb-3 flex items-center gap-2">
              <Bot size={14} />
              Recommended for you
            </h3>
            <div className="flex gap-3 overflow-x-auto pb-2">
              {recommended.slice(0, 6).map((q) => (
                <Button
                  key={q.id}
                  variant="outline"
                  size="sm"
                  onClick={() => { setSubject(q.subject || "coding"); }}
                  className="whitespace-nowrap px-3 py-2 text-xs rounded-lg border border-brand-primary/15 bg-brand-bg hover:border-brand-primary/30"
                >
                  {q.title || q.question?.slice(0, 30)}
                </Button>
              ))}
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredQuestions.length === 0 && !loading ? (
            <div className="col-span-3 flex flex-col items-center justify-center py-16 text-center">
              <BookOpen size={48} className="text-brand-muted mb-3" />
              <h3 className="font-bold text-text-primary mb-1">No questions found</h3>
              <p className="text-sm text-brand-muted">Try adjusting your filters or search query</p>
            </div>
          ) : (
            filteredQuestions.map((q) => <QuestionCard key={q.id} q={q} />)
          )}
        </div>

        {hasMore && (
          <div className="mt-6 flex justify-center">
            <Button variant="outline" size="sm" onClick={loadMore} disabled={loading}>
              {loading ? (
                <span className="flex items-center gap-2">
                  <div className="h-3 w-3 animate-spin rounded-full border-2 border-brand-primary/50 border-t-brand-primary"></div>
                  Loading...
                </span>
              ) : (
                <span>Load More</span>
              )}
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
