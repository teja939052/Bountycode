import React, { useState, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Link, useNavigate } from "react-router-dom";
import api from "@/services/api";
import { Card } from "@/components/design-system/Card";
import { Button } from "@/components/design-system/Button";
import {
  BookOpen, Search, Filter, Hash, ExternalLink, ArrowRight, Lock, Clock,
  Target, Flame, Award, BarChart, Sparkles, ChevronDown, ChevronLeft, ChevronRight,
  User, Briefcase, CheckCircle, Clock as ClockIcon, TrendingUp, RotateCcw, Eye,
  Bookmark, SortAsc, ArrowUp, ArrowDown, ArrowUpDown
} from "lucide-react";
import useReducedMotion from "@/hooks/useReducedMotion";
import useAuthStore from "@/store/authStore";
import { Emblem } from "@/components/emblems";
import VirtualList from "@/components/ui/VirtualList";
import { routeUrl } from "@/routes/helpers";

const DIFFICULTY_COLORS: Record<string, string> = {
  easy: "bg-subject-verbal/10 text-subject-verbal border border-subject-verbal/20",
  medium: "bg-subject-aptitude/10 text-subject-aptitude border border-subject-aptitude/20",
  hard: "bg-subject-boss/10 text-subject-boss border border-subject-boss/20",
  expert: "bg-subject-interview/10 text-subject-interview border border-subject-interview/20",
};

const TYPE_COLORS: Record<string, string> = {
  coding: "bg-subject-coding/10 text-subject-coding border border-subject-coding/20",
  aptitude: "bg-subject-aptitude/10 text-subject-aptitude border border-subject-aptitude/20",
  behavioral: "bg-subject-reasoning/10 text-subject-reasoning border border-subject-reasoning/20",
  system_design: "bg-subject-interview/10 text-subject-interview border border-subject-interview/20",
  hr: "bg-subject-reasoning/10 text-subject-reasoning border border-subject-reasoning/20",
};

const TYPE_LABELS: Record<string, string> = {
  coding: "Coding",
  aptitude: "Aptitude",
  behavioral: "Behavioral",
  system_design: "System Design",
  hr: "HR",
};

type PracticeMode = {
  key: "topic" | "pattern" | "company" | "mixed" | "weakness" | "bookmarked";
  label: string;
  desc: string;
  icon: React.ComponentType<any>;
};

const PRACTICE_MODES: PracticeMode[] = [
  { key: "topic", label: "Topic Practice", desc: "Practice by specific topic", icon: BookOpen },
  { key: "pattern", label: "Pattern Practice", desc: "Practice by algorithmic pattern", icon: Flame },
  { key: "company", label: "Company Practice", desc: "Practice company-specific questions", icon: Briefcase },
  { key: "mixed", label: "Mixed Practice", desc: "Random mix across all topics", icon: Sparkles },
  { key: "weakness", label: "Weakness Practice", desc: "Focus on previously incorrect questions", icon: Target },
  { key: "bookmarked", label: "Bookmarked", desc: "Your saved questions", icon: Bookmark },
];

const QUICK_FILTERS = [
  { key: "all", label: "All Problems", icon: <Hash size={13} /> },
  { key: "easy", label: "Easy", icon: <Target size={13} />, color: "text-subject-verbal" },
  { key: "medium", label: "Medium", icon: <Target size={13} />, color: "text-subject-aptitude" },
  { key: "hard", label: "Hard", icon: <Target size={13} />, color: "text-subject-boss" },
];

const CATEGORY_FILTERS = [
  { key: "all", label: "All Categories" },
  { key: "coding", label: "Coding" },
  { key: "aptitude", label: "Aptitude" },
  { key: "reasoning", label: "Reasoning" },
  { key: "sql", label: "SQL" },
  { key: "english", label: "English" },
];

const SORT_OPTIONS = [
  { key: "newest", label: "Newest", icon: <ClockIcon size={12} /> },
  { key: "difficulty_asc", label: "Easy → Hard", icon: <ArrowUp size={12} /> },
  { key: "difficulty_desc", label: "Hard → Easy", icon: <ArrowDown size={12} /> },
  { key: "acceptance", label: "Acceptance %", icon: <BarChart size={12} /> },
  { key: "upvotes", label: "Most Upvoted", icon: <Flame size={12} /> },
  { key: "title", label: "A → Z", icon: <SortAsc size={12} /> },
];

export default function PracticeArena() {
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const [selectedMode, setSelectedMode] = useState<"topic" | "pattern" | "company" | "mixed" | "weakness" | "bookmarked">("topic");
  const [page, setPage] = useState(1);
  const [quickFilter, setQuickFilter] = useState("all");
  const [category, setCategory] = useState("all");
  const [showFilters, setShowFilters] = useState(false);
  const [sortBy, setSortBy] = useState("newest");
  const [sortMenuOpen, setSortMenuOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    company: "",
    role: "",
    type: "",
    difficulty: "",
    category: "",
    topic: "",
    sub_topic: "",
    pattern: "",
    source: "",
    search: "",
  });
  const reduced = useReducedMotion();

  const [browseData, setBrowseData] = useState<{ questions: any[]; total: number; pages: number; stats?: any } | null>(null);
  const [filtersData, setFiltersData] = useState<any>(null);

  const questions = browseData?.questions || [];
  const stats = browseData?.stats || {};
  const total = browseData?.total || 0;
  const pages = browseData?.pages || 0;

  const isPro = user?.plan === "pro" || user?.plan === "lifetime";
  const questionsPracticed = Number(user?.usage?.question_bank_used) || 0;
  const FREE_LIMIT = 10;
  const reachedFreeLimit = !isPro && questionsPracticed >= FREE_LIMIT;

  const loadQuestions = async () => {
    setLoading(true);
    try {
      const params: any = {
        page,
        limit: 80,
        company: filters.company || undefined,
        role: filters.role || undefined,
        type: filters.type || undefined,
        difficulty: filters.difficulty || undefined,
        topic: filters.topic || undefined,
        sub_topic: filters.sub_topic || undefined,
        pattern: filters.pattern || undefined,
        source: filters.source || undefined,
        search: filters.search || undefined,
      };
      Object.keys(params).forEach((key) => {
        if (params[key] === undefined || params[key] === "") delete params[key];
      });
      const data = await api.questions.browse(params);
      setBrowseData(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handlePracticeClick = (questionId: string) => {
    if (reachedFreeLimit) {
      return;
    }
    navigate(`/practice/${questionId}/code`);
  };

  const handleFilterChange = (key: string, value: string) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const filteredQuestions = useMemo(() => {
    let list = [...questions];
    if (category !== "all") {
      list = list.filter((q) => q.type === category);
    }
    if (quickFilter !== "all") {
      list = list.filter((q) => q.difficulty === quickFilter);
    }
    const diffOrder = { easy: 0, medium: 1, hard: 2, expert: 3 };
    switch (sortBy) {
      case "difficulty_asc":
        list.sort((a, b) => (diffOrder[a.difficulty] ?? 9) - (diffOrder[b.difficulty] ?? 9));
        break;
      case "difficulty_desc":
        list.sort((a, b) => (diffOrder[b.difficulty] ?? 9) - (diffOrder[a.difficulty] ?? 9));
        break;
      case "acceptance":
        list.sort((a, b) => (b.acceptance_rate ?? 0) - (a.acceptance_rate ?? 0));
        break;
      case "upvotes":
        list.sort((a, b) => (b.upvotes || 0) - (a.upvotes || 0));
        break;
      case "title":
        list.sort((a, b) => (a.question_title || a.question || "").localeCompare(b.question_title || b.question || ""));
        break;
      case "newest":
      default:
        break;
    }
    return list;
  }, [questions, quickFilter, category, sortBy]);

  return (
    <div className="page-surface min-h-screen py-6 px-3 sm:px-4">
      <div className="mx-auto max-w-6xl lg:max-w-7xl">
        {/* Header */}
        <div className="mb-6 flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-[10px] font-mono uppercase tracking-[0.28em] text-primary">
              <Sparkles size={10} />
              Practice Arena
            </div>
            <h1 className="mt-2 text-3xl font-black tracking-tight text-text md:text-4xl">
              Independent Practice
            </h1>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-text-secondary">
              Practice independently to build problem-solving skills. Choose a mode,
              configure your scenario, and solve questions at your own pace.
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="primary" onClick={() => navigate("/question-bank")} size="sm">
              Browse All Questions
            </Button>
            {reachedFreeLimit && !isPro && (
              <Button variant="outline" size="sm" onClick={() => navigate("/pricing")}>
                Upgrade to Pro
              </Button>
            )}
          </div>
        </div>

        {/* Practice Modes */}
        <Card className="p-4 mb-6">
          <div className="flex items-center gap-3 mb-4">
            <Hash size={16} className="text-primary" />
            <h2 className="text-sm font-bold text-text-primary">Choose Practice Mode</h2>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
            {PRACTICE_MODES.map((mode) => (
              <Button
                key={mode.key}
                variant={selectedMode === mode.key ? "primary" : "outline"}
                size="sm"
                className="w-full text-left text-sm font-medium"
                onClick={() => setSelectedMode(mode.key)}
              >
                <div className="flex items-center gap-2 shrink-0">
                  {React.createElement(mode.icon)}
                  <span>{mode.label}</span>
                </div>
                <span className="ml-auto text-[10px] text-text-muted">{mode.desc}</span>
              </Button>
            ))}
          </div>
        </Card>

        {/* Question List */}
        <div className="flex gap-3 mb-6">
          <div className="relative flex-1">
            <Search size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted" />
            <input
              type="text"
              placeholder="Search questions by name, topic, or company..."
              value={filters.search}
              onChange={(e) => handleFilterChange("search", e.target.value)}
              className="w-full pl-10 pr-4 py-3 border border-border/50 rounded-xl bg-white focus:border-primary focus:ring-1 focus:ring-primary text-text text-sm placeholder-text-text-muted"
            />
          </div>
          <div className="relative">
            <button
              onClick={() => setSortMenuOpen(!sortMenuOpen)}
              className="flex items-center gap-2 rounded-xl border border-border/50 bg-white px-3 py-3 font-medium text-text-secondary transition-colors hover:border-primary/50"
            >
              <ArrowUpDown size={16} />
              <span className="text-xs hidden sm:inline">{SORT_OPTIONS.find(s => s.key === sortBy)?.label || "Sort"}</span>
            </button>
            {sortMenuOpen && (
              <>
                <div className="fixed inset-0 z-30" onClick={() => setSortMenuOpen(false)} />
                <div className="absolute right-0 left-0 top-full z-40 mt-1 w-full rounded-2xl border border-border bg-white shadow-card py-1 sm:left-auto sm:w-auto sm:min-w-[176px]">
                  {SORT_OPTIONS.map((opt) => (
                    <button
                      key={opt.key}
                      onClick={() => { setSortBy(opt.key); setSortMenuOpen(false); }}
                      className={`flex items-center justify-between gap-2 w-full px-3 py-2.5 text-xs transition-colors ${
                        sortBy === opt.key
                          ? "bg-primary/10 text-primary font-semibold border border-primary/20"
                          : "text-text-secondary hover:bg-gray-50 hover:text-text"
                      }`}
                    >
                      <span className="flex items-center gap-1.5">{opt.icon} {opt.label}</span>
                      {sortBy === opt.key && (
                        <svg className="w-3 h-3 text-primary" fill="currentColor" viewBox="0 0 20 20">
                          <path fillRule="evenodd" d="M16.707 5.293a1 1 0 0 1 0 1.414l-6 6a1 1 0 0 1-1.414 0l-3-3a1 1 0 1 1 1.414-1.414L10 10.586l5.293-5.293a1 1 0 0 1 1.414 0z" clipRule="evenodd" />
                        </svg>
                      )}
                    </button>
                  ))}
                </div>
              </>
            )}
          </div>
          <Button
            variant={showFilters || filters.difficulty || filters.category ? "primary" : "outline"}
            onClick={() => setShowFilters(!showFilters)}
            size="md"
            leftIcon={<Filter size={18} />}
            className={`flex items-center gap-2 ${showFilters || filters.difficulty || filters.category ? "" : "text-text-secondary"}`}
          >
            Filters
          </Button>
        </div>

        {/* Advanced Filters */}
        {showFilters && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            className="mb-6"
          >
            <Card className="p-4">
              <div className="grid md:grid-cols-4 gap-4">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-text-muted mb-1 block">
                    Difficulty
                  </label>
                  <select
                    value={filters.difficulty}
                    onChange={(e) => handleFilterChange("difficulty", e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-border bg-white text-text text-sm focus:border-primary focus:ring-1 focus:ring-primary"
                  >
                    <option value="">All Levels</option>
                    <option value="easy">Easy</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                    <option value="expert">Expert</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-text-muted mb-1 block">
                    Type
                  </label>
                  <select
                    value={filters.type}
                    onChange={(e) => handleFilterChange("type", e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-border bg-white text-text text-sm focus:border-primary focus:ring-1 focus:ring-primary"
                  >
                    <option value="">All Types</option>
                    <option value="coding">Coding</option>
                    <option value="aptitude">Aptitude</option>
                    <option value="reasoning">Reasoning</option>
                    <option value="sql">SQL</option>
                    <option value="english">English</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-text-muted mb-1 block">
                    Company
                  </label>
                  <select
                    value={filters.company}
                    onChange={(e) => handleFilterChange("company", e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-border bg-white text-text text-sm focus:border-primary focus:ring-1 focus:ring-primary"
                  >
                    <option value="">All Companies</option>
                    <option value="TCS">TCS</option>
                    <option value="Infosys">Infosys</option>
                    <option value="Google">Google</option>
                    <option value="Amazon">Amazon</option>
                    <option value="Microsoft">Microsoft</option>
                    <option value="Meta">Meta</option>
                    <option value="Wipro">Wipro</option>
                    <option value="Uber">Uber</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-text-muted mb-1 block">
                    Category
                  </label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-border bg-white text-text text-sm focus:border-primary focus:ring-1 focus:ring-primary"
                  >
                    {CATEGORY_FILTERS.map((f) => (
                      <option key={f.key} value={f.key}>
                        {f.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </Card>
          </motion.div>
        )}

        {/* Loading */}
        {loading ? (
          <div className="flex justify-center py-10">
            <div className="space-y-3" style={{ width: "240px" }}>
              {[1, 2, 3, 4, 5].map((i) => (
                <div key={i} className="h-20 rounded-xl border border-white/10 bg-white/5 animate-pulse" />
              ))}
            </div>
          </div>
        ) : filteredQuestions.length === 0 ? (
          <Card className="text-center py-12">
            <BookOpen size={48} className="mx-auto text-text-muted mb-4" />
            <p className="text-text-muted mb-2">No questions found</p>
            <p className="text-[10px] text-text-muted">Try adjusting your filters or practice mode</p>
          </Card>
        ) : (
          <div className="space-y-2">
            <VirtualList
              items={filteredQuestions}
              height={Math.min(600, filteredQuestions.length * 76)}
              itemHeight={76}
              renderItem={(q: any, index: number) => {
                const rank = (page - 1) * 80 + index + 1;
                return (
                  <div
                    className="group flex items-center gap-3 rounded-2xl border px-4 py-3 transition-all cursor-pointer border-border/30 bg-white hover:border-primary/50 hover:shadow-card-hover"
                    onClick={() => handlePracticeClick(q.id)}
                  >
                    <div className="flex w-12 shrink-0 flex-col items-center justify-center text-center">
                      <span className="text-[10px] font-mono uppercase tracking-[0.22em] text-text-muted">#{rank}</span>
                      <div className="mt-1">
                        <div className="h-4 w-4 rounded-full border-2 border-border/50 group-hover:border-primary transition-colors" />
                      </div>
                    </div>
                    <div className="shrink-0">
                      <Emblem
                        question={q}
                        difficulty={q.difficulty}
                        size="xs"
                        animated={false}
                        glow={false}
                      />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <span className="truncate text-sm font-semibold text-text md:text-base">{q.question_title || q.question}</span>
                      </div>
                      <div className="mt-1 flex flex-wrap items-center gap-2">
                        <span className={`rounded px-1.5 py-0.5 text-[10px] ${DIFFICULTY_COLORS[q.difficulty] || ""}`}>
                          {q.difficulty}
                        </span>
                        {(Array.isArray(q.company) ? q.company.slice(0, 2) : [q.company].filter(Boolean).slice(0, 2)).map((co: string) => (
                          <span key={co} className="rounded-full bg-border/50 px-1.5 py-0.5 text-[10px] font-medium text-text-secondary">
                            {co}
                          </span>
                        ))}
                        <span className="text-[10px] text-text-muted">{q.topic}{q.sub_topic ? ` · ${q.sub_topic}` : ""}</span>
                        <span className={`rounded-full px-1.5 py-0.5 text-[10px] font-medium ${TYPE_COLORS[q.type] || ""}`}>
                          {TYPE_LABELS[q.type] || q.type}
                        </span>
                      </div>
                    </div>
                    <ArrowRight size={14} className="shrink-0 text-text-muted transition-colors group-hover:text-primary" />
                  </div>
                );
              }}
            />
          </div>
        )}

        {/* Pagination */}
        {pages > 1 && (
          <div className="flex items-center justify-center gap-1 mt-8">
            <button
              onClick={() => setPage(Math.max(1, page - 1))}
              disabled={page === 1}
              className="p-2 rounded-xl text-text-muted hover:bg-gray-50 disabled:opacity-30"
            >
              <ChevronLeft size={16} />
            </button>
            {Array.from({ length: Math.min(pages, 7) }, (_, i) => {
              let pageNum: number;
              if (pages <= 7) {
                pageNum = i + 1;
              } else if (page <= 4) {
                pageNum = i + 1;
              } else if (page >= pages - 3) {
                pageNum = pages - 6 + i;
              } else {
                pageNum = page - 3 + i;
              }
              return (
                <button
                  key={pageNum}
                  onClick={() => setPage(pageNum)}
                  className={`h-9 w-8 rounded-xl text-xs font-medium transition-colors ${
                    page === pageNum
                      ? "bg-primary text-text-primary shadow-primary"
                      : "text-text-muted hover:bg-gray-50"
                  }`}
                >
                  {pageNum}
                </button>
              );
            })}
            <button
              onClick={() => setPage(Math.min(pages, page + 1))}
              disabled={page === pages}
              className="p-2 rounded-xl text-text-muted hover:bg-gray-50 disabled:opacity-30"
            >
              <ChevronRight size={16} />
            </button>
            <span className="ml-3 text-xs text-text-muted">{total} problems</span>
          </div>
        )}
      </div>
    </div>
  );
}

const reduced2 = typeof window !== "undefined" ? window.matchMedia("(prefers-reduced-motion: reduce)").matches : false;