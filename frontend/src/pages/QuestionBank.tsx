import { FormEvent, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Check,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Eye,
  Filter,
  Layers3,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Target,
  X,
} from "lucide-react";
import { Card } from "../design-system/Card";
import { Button } from "../design-system/Button";
import {
  useBrowseQuestions,
  useQuestionFilters,
  type QuestionItem,
} from "../hooks/useQuestions";

const PAGE_SIZE = 50;

type SelectFilter = "company" | "topic" | "difficulty" | "type" | "pattern" | "skill";
type SortOrder = "recommended" | "difficulty_asc" | "difficulty_desc" | "time_asc" | "time_desc" | "title";

type BrowseQuestion = QuestionItem & {
  title?: string;
  companies?: string[];
  trust_status?: string;
  serving_status?: string;
  estimated_minutes?: number;
  language?: string;
  solved?: boolean;
  progress?: number;
  status?: string;
  visual_available?: boolean;
  visualization_available?: boolean;
  visual_status?: string;
  visualization_status?: string;
  visualization?: { available?: boolean; status?: string } | null;
  skill_id?: string;
  repair_priority?: string | number;
  readiness_priority?: string | number;
  repair?: { priority?: string | number; available?: boolean } | null;
  readiness?: { priority?: string | number; available?: boolean } | null;
  release?: { trust_status?: string; serving_status?: string } | null;
};

type FilterState = Record<SelectFilter, string>;

const EMPTY_FILTERS: FilterState = {
  company: "",
  topic: "",
  difficulty: "",
  type: "",
  pattern: "",
  skill: "",
};

const SORT_OPTIONS: Array<{ value: SortOrder; label: string }> = [
  { value: "recommended", label: "Recommended catalog order" },
  { value: "difficulty_asc", label: "Difficulty · easier first" },
  { value: "difficulty_desc", label: "Difficulty · harder first" },
  { value: "time_asc", label: "Shortest session" },
  { value: "time_desc", label: "Longest session" },
  { value: "title", label: "Title A–Z" },
];

const humanize = (value: string) =>
  value
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

const textValue = (value: unknown) =>
  typeof value === "string" && value.trim() ? value.trim() : "";

const questionTitle = (question: BrowseQuestion) =>
  textValue(question.title) ||
  textValue(question.question_title) ||
  textValue(question.question) ||
  "Untitled question";

const companyValues = (question: BrowseQuestion) => {
  const values = question.companies ?? question.company;
  if (Array.isArray(values)) return values.filter((value): value is string => Boolean(textValue(value)));
  return textValue(values) ? [textValue(values)] : [];
};

const normalized = (value: unknown) => textValue(value).toLocaleLowerCase();

function statusLabel(value: string) {
  return humanize(value.toLowerCase());
}

function publicationBadges(question: BrowseQuestion) {
  const trust = textValue(question.trust_status) || textValue(question.release?.trust_status);
  const serving = textValue(question.serving_status) || textValue(question.release?.serving_status);
  const values = [trust || "trust status unavailable", serving || "serving status unavailable"];
  return values.map((value) => ({
    label: statusLabel(value),
    tone: normalized(value) === "trusted" || normalized(value) === "published"
      ? "positive"
      : "warning",
  }));
}

function visualBadge(question: BrowseQuestion) {
  const visualization = question.visualization;
  const explicitAvailable = question.visual_available ?? question.visualization_available ?? visualization?.available;
  const explicitStatus = textValue(question.visual_status) || textValue(question.visualization_status) || textValue(visualization?.status);

  if (explicitAvailable === true || ["available", "ready", "ok"].includes(normalized(explicitStatus))) {
    return { label: "Visual ready", tone: "positive" as const };
  }
  if (explicitAvailable === false || ["unavailable", "unsupported"].includes(normalized(explicitStatus))) {
    return { label: "Visual unavailable", tone: "warning" as const };
  }
  return { label: "Visual status unavailable", tone: "warning" as const };
}

function priorityBadges(question: BrowseQuestion) {
  const repair = question.repair_priority ?? question.repair?.priority;
  const readiness = question.readiness_priority ?? question.readiness?.priority;
  return [
    typeof repair === "number" || textValue(repair)
      ? { label: `Repair ${statusLabel(String(repair))}`, tone: "warning" as const }
      : null,
    typeof readiness === "number" || textValue(readiness)
      ? { label: `Readiness ${statusLabel(String(readiness))}`, tone: "positive" as const }
      : null,
  ].filter((value): value is { label: string; tone: "warning" | "positive" } => Boolean(value));
}

function progressLabel(question: BrowseQuestion) {
  if (question.solved === true || normalized(question.status) === "solved") return "Solved";
  if (typeof question.progress === "number" && Number.isFinite(question.progress)) {
    return `${Math.max(0, Math.min(100, Math.round(question.progress)))}% complete`;
  }
  if (["attempted", "in_progress"].includes(normalized(question.status))) return "In progress";
  return "";
}

function Badge({ label, tone = "neutral" }: { label: string; tone?: "neutral" | "positive" | "warning" }) {
  const styles = tone === "positive"
    ? "border-subject-verbal/30 bg-subject-verbal/10 text-subject-verbal"
    : tone === "warning"
      ? "border-subject-boss/30 bg-subject-boss/10 text-subject-boss"
      : "border-border bg-surface-hover text-text-muted";
  return <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] ${styles}`}>{label}</span>;
}

function FilterSelect({
  label,
  value,
  values,
  onChange,
}: {
  label: string;
  value: string;
  values: string[];
  onChange: (value: string) => void;
}) {
  if (values.length === 0) return null;
  return (
    <label className="grid gap-2 text-xs font-semibold text-text-secondary">
      {label}
      <select
        aria-label={label}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="min-h-10 w-full rounded-xl border border-border bg-surface px-3 text-sm font-normal text-text outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20"
      >
        <option value="">All {label.toLocaleLowerCase()}</option>
        {values.map((option) => <option key={option} value={option}>{humanize(option)}</option>)}
      </select>
    </label>
  );
}

function SortSelect({ value, onChange }: { value: SortOrder; onChange: (value: SortOrder) => void }) {
  return (
    <label className="grid min-w-52 gap-2 text-xs font-semibold text-text-secondary">
      Sort catalog
      <select
        aria-label="Sort catalog"
        value={value}
        onChange={(event) => onChange(event.target.value as SortOrder)}
        className="min-h-11 w-full rounded-xl border border-border bg-surface px-3 text-sm font-normal text-text outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20"
      >
        {SORT_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </label>
  );
}

function QuestionRow({ question, index, page }: { question: BrowseQuestion; index: number; page: number }) {
  const title = questionTitle(question);
  const companies = companyValues(question);
  const visual = visualBadge(question);
  const priorities = priorityBadges(question);
  const progress = progressLabel(question);
  const publication = publicationBadges(question);
  const difficulty = textValue(question.difficulty);
  const topic = textValue(question.topic);
  const subTopic = textValue(question.sub_topic);
  const pattern = textValue(question.pattern);
  const type = textValue(question.type);
  const skill = textValue(question.skill_id);
  const language = textValue(question.language);
  const estimatedMinutes = typeof question.estimated_minutes === "number" ? question.estimated_minutes : null;

  return (
    <Card pad="none" className="group overflow-hidden">
      <div className="grid gap-4 p-4 sm:p-5 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-center">
        <div className="flex min-w-0 gap-3">
          <div className="hidden h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-border bg-surface-hover text-xs font-mono text-text-muted sm:flex">
            {String((page - 1) * PAGE_SIZE + index + 1).padStart(2, "0")}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              {difficulty && <Badge label={statusLabel(difficulty)} />}
              {type && <span className="text-xs font-semibold text-text-muted">{humanize(type)}</span>}
              {progress && <Badge label={progress} tone="positive" />}
            </div>
            <h2 className="mt-2 truncate text-base font-bold text-text sm:text-lg">{title}</h2>
            <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-text-muted">
              {topic && <span>{humanize(topic)}</span>}
              {subTopic && <><span aria-hidden="true">·</span><span>{humanize(subTopic)}</span></>}
              {pattern && <><span aria-hidden="true">·</span><span>{humanize(pattern)}</span></>}
              {skill && <><span aria-hidden="true">·</span><span>{humanize(skill)}</span></>}
              {language && <><span aria-hidden="true">·</span><span>{language}</span></>}
              {estimatedMinutes !== null && <><span aria-hidden="true">·</span><span className="inline-flex items-center gap-1"><Clock3 size={12} />{estimatedMinutes} min</span></>}
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              {companies.map((company) => <Badge key={company} label={company} />)}
              {publication.map((badge) => <Badge key={`${badge.label}-${question.id}`} label={badge.label} tone={badge.tone as "neutral" | "positive"} />)}
              {visual && <Badge label={visual.label} tone={visual.tone} />}
              {priorities.map((badge) => <Badge key={`${badge.label}-${question.id}`} label={badge.label} tone={badge.tone} />)}
            </div>
          </div>
        </div>

        <Link
          to={`/solve/${encodeURIComponent(question.id)}`}
          aria-label={`Solve ${title}`}
          className="inline-flex min-h-10 items-center justify-center gap-2 rounded-xl border border-primary/40 bg-primary/10 px-4 text-sm font-bold text-primary transition hover:border-primary hover:bg-primary hover:text-primary-text focus:outline-none focus:ring-2 focus:ring-primary/30 lg:min-w-32"
        >
          {progress === "Solved" ? <Check size={15} aria-hidden="true" /> : <Eye size={15} aria-hidden="true" />}
          {progress === "Solved" ? "Review" : "Solve"}
          <ArrowRight size={15} aria-hidden="true" />
        </Link>
      </div>
    </Card>
  );
}

function Pagination({ page, pages, total, onChange }: { page: number; pages: number; total: number; onChange: (page: number) => void }) {
  if (pages <= 1) return null;
  const start = Math.max(1, Math.min(page - 2, pages - 4));
  const pageNumbers = Array.from({ length: Math.min(5, pages) }, (_, index) => start + index).filter((value) => value <= pages);
  return (
    <nav className="mt-6 flex flex-wrap items-center justify-center gap-2" aria-label="Question pages">
      <Button variant="outline" size="sm" aria-label="Previous page" disabled={page === 1} onClick={() => onChange(page - 1)} leftIcon={<ChevronLeft size={15} />}>
        Previous
      </Button>
      <div className="flex items-center gap-1">
        {pageNumbers.map((number) => (
          <button
            key={number}
            type="button"
            aria-current={number === page ? "page" : undefined}
            onClick={() => onChange(number)}
            className={`h-9 min-w-9 rounded-lg px-2 text-sm font-semibold transition ${number === page ? "bg-primary text-primary-text" : "text-text-muted hover:bg-surface-hover hover:text-text"}`}
          >
            {number}
          </button>
        ))}
      </div>
      <Button variant="outline" size="sm" aria-label="Next page" disabled={page === pages} onClick={() => onChange(page + 1)} rightIcon={<ChevronRight size={15} />}>
        Next
      </Button>
      <span className="w-full text-center text-xs text-text-muted">{total} questions · page {page} of {pages}</span>
    </nav>
  );
}

export default function QuestionBank() {
  const [filters, setFilters] = useState<FilterState>(EMPTY_FILTERS);
  const [searchDraft, setSearchDraft] = useState("");
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<SortOrder>("recommended");
  const [page, setPage] = useState(1);
  const [filtersOpen, setFiltersOpen] = useState(true);

  const filtersQuery = useQuestionFilters();
  const browseQuery = useBrowseQuestions(
    useMemo(() => ({
      company: filters.company || undefined,
      topic: filters.topic || undefined,
      difficulty: filters.difficulty || undefined,
      type: filters.type || undefined,
      pattern: filters.pattern || undefined,
      skill_id: filters.skill || undefined,
      sort,
      search: search || undefined,
    }), [filters, search, sort]),
    page,
    PAGE_SIZE,
  );

  const availableFilters = filtersQuery.data;
  const questions = (browseQuery.data?.questions ?? []) as BrowseQuestion[];
  const total = typeof browseQuery.data?.total === "number" ? browseQuery.data.total : questions.length;
  const pages = typeof browseQuery.data?.pages === "number" ? browseQuery.data.pages : (total > 0 ? Math.ceil(total / PAGE_SIZE) : 0);

  const filterOptions = useMemo(() => ({
    company: availableFilters?.companies ?? [],
    topic: availableFilters?.topics ?? [],
    difficulty: availableFilters?.difficulties ?? [],
    type: availableFilters?.types ?? [],
    pattern: availableFilters?.patterns ?? [],
    skill: availableFilters?.skills ?? [],
  }), [availableFilters]);

  const activeFilterCount = Object.values(filters).filter(Boolean).length + (search ? 1 : 0);
  const sortIsActive = sort !== "recommended";
  const hasError = Boolean(browseQuery.error || filtersQuery.error);

  const updateFilter = (key: SelectFilter, value: string) => {
    setFilters((current) => ({ ...current, [key]: value }));
    setPage(1);
  };

  const submitSearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSearch(searchDraft.trim());
    setPage(1);
  };

  const clearAll = () => {
    setFilters(EMPTY_FILTERS);
    setSearchDraft("");
    setSearch("");
    setSort("recommended");
    setPage(1);
  };

  const retry = () => {
    void filtersQuery.refetch();
    void browseQuery.refetch();
  };

  return (
    <main className="min-h-screen bg-canvas px-4 py-6 md:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="mb-6 flex flex-col gap-5 rounded-3xl border border-border bg-surface p-5 shadow-card sm:p-7 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl">
            <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.2em] text-primary">
              <Sparkles size={13} aria-hidden="true" /> Question bank
            </div>
            <h1 className="font-display text-3xl font-extrabold tracking-tight text-text sm:text-4xl">Pick a problem. Build the skill.</h1>
            <p className="mt-3 text-sm leading-6 text-text-muted">Every published problem opens in the shared solving workspace with its returned metadata, progress, and visual learning surface.</p>
            <div className="mt-4 flex flex-wrap items-center gap-2" aria-label="Catalog release state">
              {browseQuery.data?.catalog?.trust_status && <Badge label={`Trust · ${statusLabel(browseQuery.data.catalog.trust_status)}`} tone={normalized(browseQuery.data.catalog.trust_status) === "trusted" ? "positive" : "warning"} />}
              {browseQuery.data?.catalog?.serving_status && <Badge label={`Serving · ${statusLabel(browseQuery.data.catalog.serving_status)}`} tone={normalized(browseQuery.data.catalog.serving_status) === "published" ? "positive" : "warning"} />}
              {!browseQuery.data?.catalog && <span className="text-xs text-text-muted">Release status is supplied per question.</span>}
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-3 rounded-2xl border border-border bg-surface-hover px-4 py-3 text-xs text-text-muted">
            <Layers3 size={17} className="text-primary" aria-hidden="true" />
            <span><strong className="text-text">{total}</strong> questions in this view</span>
          </div>
        </header>

        <div className="grid gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
          <aside className={`${filtersOpen ? "block" : "hidden lg:block"}`} aria-label="Question filters">
            <Card pad="md" className="lg:sticky lg:top-6">
              <div className="mb-5 flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm font-bold text-text"><SlidersHorizontal size={16} /> Filters</div>
                {activeFilterCount > 0 && <button type="button" onClick={clearAll} className="text-xs font-semibold text-primary hover:underline">Clear all</button>}
              </div>
              <div className="grid gap-4">
                <FilterSelect label="Company" value={filters.company} values={filterOptions.company} onChange={(value) => updateFilter("company", value)} />
                <FilterSelect label="Domain" value={filters.topic} values={filterOptions.topic} onChange={(value) => updateFilter("topic", value)} />
                <FilterSelect label="Difficulty" value={filters.difficulty} values={filterOptions.difficulty} onChange={(value) => updateFilter("difficulty", value)} />
                <FilterSelect label="Question type" value={filters.type} values={filterOptions.type} onChange={(value) => updateFilter("type", value)} />
                <FilterSelect label="Pattern" value={filters.pattern} values={filterOptions.pattern} onChange={(value) => updateFilter("pattern", value)} />
                <FilterSelect label="Skill" value={filters.skill} values={filterOptions.skill} onChange={(value) => updateFilter("skill", value)} />
              </div>
              {filtersQuery.isLoading && <p className="mt-4 text-xs text-text-muted">Loading available filters…</p>}
              {filtersQuery.error && <p className="mt-4 text-xs text-subject-boss">Filter metadata could not be loaded.</p>}
            </Card>
          </aside>

          <section className="min-w-0">
            <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <form className="flex min-w-0 flex-1 gap-2" onSubmit={submitSearch} role="search">
                <label className="relative min-w-0 flex-1">
                  <Search size={17} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-text-muted" aria-hidden="true" />
                  <input
                    value={searchDraft}
                    onChange={(event) => setSearchDraft(event.target.value)}
                    placeholder="Search title, domain, pattern, or company"
                    aria-label="Search questions"
                    className="min-h-11 w-full rounded-xl border border-border bg-surface pl-10 pr-10 text-sm text-text outline-none transition placeholder:text-text-muted focus:border-primary focus:ring-2 focus:ring-primary/20"
                  />
                  {searchDraft && <button type="button" onClick={() => { setSearchDraft(""); setSearch(""); setPage(1); }} aria-label="Clear search" className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text"><X size={15} /></button>}
                </label>
                <Button type="submit" size="md" leftIcon={<Search size={15} />}>Search</Button>
              </form>
              <SortSelect value={sort} onChange={(value) => { setSort(value); setPage(1); }} />
              <Button type="button" variant="outline" size="md" className="lg:hidden" onClick={() => setFiltersOpen((open) => !open)} leftIcon={<Filter size={15} />}>{filtersOpen ? "Hide filters" : "Filters"}</Button>
            </div>

            {(activeFilterCount > 0 || sortIsActive) && (
              <div className="mb-4 flex flex-wrap items-center gap-2" aria-label="Active filters">
                <span className="text-xs font-semibold text-text-muted">Active:</span>
                {Object.entries(filters).filter(([, value]) => value).map(([key, value]) => <Badge key={key} label={`${humanize(key)}: ${humanize(value)}`} />)}
                {search && <Badge label={`Search: ${search}`} />}
                {sortIsActive && <Badge label={`Sort: ${SORT_OPTIONS.find((option) => option.value === sort)?.label ?? sort}`} />}
                <button type="button" className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline" onClick={clearAll}>Reset <X size={12} /></button>
              </div>
            )}

            {hasError ? (
              <Card className="py-14 text-center" role="alert">
                <AlertCircle size={32} className="mx-auto text-subject-boss" aria-hidden="true" />
                <h2 className="mt-4 text-lg font-bold text-text">Question bank unavailable</h2>
                <p className="mx-auto mt-2 max-w-md text-sm text-text-muted">The server did not return the question catalog. Nothing was filled in locally.</p>
                <Button type="button" variant="outline" className="mt-5" onClick={retry}>Try again</Button>
              </Card>
            ) : browseQuery.isLoading ? (
              <div className="grid gap-3" role="status" aria-label="Loading questions">
                {Array.from({ length: 5 }, (_, index) => <Card key={index} className="h-32 animate-pulse bg-surface-hover" />)}
              </div>
            ) : questions.length === 0 ? (
              <Card className="py-14 text-center">
                <Target size={32} className="mx-auto text-text-muted" aria-hidden="true" />
                <h2 className="mt-4 text-lg font-bold text-text">No questions match these filters</h2>
                <p className="mx-auto mt-2 max-w-md text-sm text-text-muted">Try another search or clear a filter. Results come only from the server-published catalog.</p>
                {activeFilterCount > 0 && <Button type="button" variant="outline" className="mt-5" onClick={clearAll}>Clear filters</Button>}
              </Card>
            ) : (
              <>
                <div className="mb-3 flex items-center justify-between text-xs text-text-muted">
                  <span>{search ? `${questions.length} matching questions on this page` : `${questions.length} questions on this page`}</span>
                  <span className="inline-flex items-center gap-1"><ShieldCheck size={13} className="text-subject-verbal" /> Server catalog</span>
                </div>
                <div className="grid gap-3">
                  {questions.map((question, index) => <QuestionRow key={question.id} question={question} index={index} page={page} />)}
                </div>
                <Pagination page={page} pages={pages} total={total} onChange={setPage} />
              </>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}
