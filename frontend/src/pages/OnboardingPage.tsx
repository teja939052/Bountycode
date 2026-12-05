import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, CheckCircle, Play, User, GraduationCap, Briefcase,
  Clock, Calendar, Target, Menu, ChevronRight, Rocket
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

type OnboardingStep =
  | "welcome"
  | "preparation_level"
  | "language"
  | "companies"
  | "deadline"
  | "study_time"
  | "study_days"
  | "previous_prep"
  | "preferences"
  | "complete";

const STEP_TITLES: Record<OnboardingStep, string> = {
  welcome: "Welcome to BountyCode",
  preparation_level: "Current Preparation Level",
  language: "Preferred Programming Language",
  companies: "Target Companies",
  deadline: "Placement Deadline",
  study_time: "Daily Study Time",
  study_days: "Available Study Days",
  previous_prep: "Previous Preparation",
  preferences: "Learning Preferences",
  complete: "All Set!",
};

const STEPS: OnboardingStep[] = [
  "welcome",
  "preparation_level",
  "language",
  "companies",
  "deadline",
  "study_time",
  "study_days",
  "previous_prep",
  "preferences",
  "complete",
];

interface OnboardingData {
  preparation_level?: "beginner" | "intermediate" | "advanced";
  language?: "c" | "cpp" | "python" | "java";
  companies?: string[];
  deadline_days?: number;
  study_time_minutes?: number;
  study_days_per_week?: number;
  previous_prep?: "none" | "some" | "extensive";
  preferences?: {
    visual_learning?: boolean;
    hands_on_coding?: boolean;
    mock_interviews?: boolean;
    aptitude_focus?: boolean;
  };
}

const LANGUAGES = [
  { id: "python", name: "Python", emoji: "🐍", description: "Beginner-friendly, widely used in placements" },
  { id: "cpp", name: "C++", emoji: "🔷", description: "Performance-focused, common in DSA" },
  { id: "java", name: "Java", emoji: "☕", description: "Enterprise standard, TCS/Infosys favorite" },
  { id: "c", name: "C", emoji: "⚙️", description: "Systems programming, memory management" },
];

const COMPANIES = [
  { id: "tcs", name: "TCS", description: "Tata Consultancy Services" },
  { id: "infosys", name: "Infosys", description: "Infosys Limited" },
  { id: "wipro", name: "Wipro", description: "Wipro Limited" },
  { id: "accenture", name: "Accenture", description: "Accenture PLC" },
  { id: "cognizant", name: "Cognizant", description: "Cognizant Technology" },
  { id: "capgemini", name: "Capgemini", description: "Capgemini Group" },
  { id: "tech_mahindra", name: "Tech Mahindra", description: "Tech Mahindra" },
  { id: "hcltech", name: "HCLTech", description: "HCL Technologies" },
  { id: "ltimindtree", name: "LTIMindtree", description: "LTIMindtree" },
];

const DEADLINE_OPTIONS = [
  { days: 30, label: "30 days", description: "Intensive preparation" },
  { days: 60, label: "60 days", description: "Standard timeline" },
  { days: 90, label: "90 days", description: "Comprehensive prep" },
  { days: 180, label: "180 days", description: "Long-term preparation" },
];

const STUDY_TIME_OPTIONS = [
  { minutes: 30, label: "30 minutes" },
  { minutes: 60, label: "1 hour", recommended: true },
  { minutes: 90, label: "1.5 hours" },
  { minutes: 120, label: "2 hours" },
];

const STUDY_DAYS_OPTIONS = [
  { days: 3, label: "3 days/week" },
  { days: 5, label: "5 days/week", recommended: true },
  { days: 7, label: "Daily" },
];

export default function OnboardingPage() {
  const navigate = useNavigate();
  const [stepIndex, setStepIndex] = useState(0);
  const [data, setData] = useState<OnboardingData>({});
  const [submitting, setSubmitting] = useState(false);

  const step = STEPS[stepIndex];
  const progress = ((stepIndex + 1) / STEPS.length) * 100;

  const setField = useCallback(
    (key: string, value: any) => {
      setData((d) => ({ ...d, [key]: value }));
    },
    []
  );

  const goNext = useCallback((): void => {
    if (stepIndex < STEPS.length - 1) {
      setStepIndex((i) => i + 1);
    } else {
      submitOnboarding();
    }
  }, [stepIndex]);

  const goPrev = useCallback((): void => {
    if (stepIndex > 0) setStepIndex((i) => i - 1);
  }, [stepIndex]);

  const submitOnboarding = useCallback(async (): Promise<void> => {
    setSubmitting(true);
    try {
      await api.onboarding.savePreferences({
        career_goals: (data.companies || []).map((c) => c),
        tech_interests: [data.language || "python", ...((data.companies || []) as string[])],
      });
      navigate("/today");
    } catch {
      // fail-open
    } finally {
      setSubmitting(false);
    }
  }, [data, navigate]);

  const isComplete = (): boolean => {
    switch (step) {
      case "welcome":
        return true;
      case "preparation_level":
        return !!data.preparation_level;
      case "language":
        return !!data.language;
      case "companies":
        return !!(data.companies && data.companies.length > 0);
      case "deadline":
        return !!data.deadline_days;
      case "study_time":
        return !!data.study_time_minutes;
      case "study_days":
        return !!data.study_days_per_week;
      case "previous_prep":
        return !!data.previous_prep;
      case "preferences":
        return true;
      case "complete":
        return true;
    }
  };

  return (
    <div className="min-h-screen bg-canvas">
      <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
        <div className="flex items-center justify-between">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate("/today")}
            disabled={stepIndex === 0}
          >
            <ArrowLeft size={16} className="mr-2" /> Back to Today
          </Button>
          <div className="flex items-center gap-4">
            <span className="text-xs font-mono text-text-muted">
              Step {stepIndex + 1} of {STEPS.length}
            </span>
            <div className="w-24 h-2 bg-surface rounded-full overflow-hidden">
              <div className={`h-full bg-primary transition-all duration-300`} style={{ width: `${progress}%` }} />
            </div>
            <span className="text-xs font-mono text-text-muted">{Math.round(progress)}%</span>
          </div>
        </div>
      </header>

      <div className="px-6 py-8 max-w-2xl mx-auto">
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -20 }}
          className="max-w-lg mx-auto"
        >
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center text-primary-text text-lg font-bold">
                  {stepIndex + 1}
                </div>
                <div>
                  <h2 className="font-bold text-text-primary text-xl">{STEP_TITLES[step]}</h2>
                  <p className="text-xs text-text-muted">
                    Help us personalize your learning journey
                  </p>
                </div>
              </div>
            </div>
          </Card>

          {/* Welcome */}
          {step === "welcome" && (
            <Card interactive={false} tone="bounty" className="mb-6">
              <div className="p-8 text-center">
                <div className="text-4xl mb-4">🚀</div>
                <h3 className="font-bold text-text-primary text-lg mb-2">Welcome to BountyCode</h3>
                <p className="text-sm text-text-secondary mb-6">
                  Build your personalized placement journey. We'll assess your
                  current level, create a custom roadmap, and guide you through
                  interactive laboratories designed for TCS, Infosys, Wipro,
                  Accenture and more.
                </p>
                <div className="grid grid-cols-3 gap-4 mb-6">
                  <div className="p-3 rounded-lg bg-surface border border-border">
                    <div className="text-xs text-text-muted">Personalized</div>
                    <div className="text-sm font-bold text-text-primary">Roadmap</div>
                  </div>
                  <div className="p-3 rounded-lg bg-surface border border-border">
                    <div className="text-xs text-text-muted">Interactive</div>
                    <div className="text-sm font-bold text-text-primary">Laboratories</div>
                  </div>
                  <div className="p-3 rounded-lg bg-surface border border-border">
                    <div className="text-xs text-text-muted">Company</div>
                    <div className="text-sm font-bold text-text-primary">Focus</div>
                  </div>
                </div>
                <Button variant="primary" onClick={goNext} className="w-full">
                  <Play size={14} className="mr-2" /> Get Started
                </Button>
              </div>
            </Card>
          )}

          {/* Preparation level */}
          {step === "preparation_level" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  How would you rate your current coding and DSA knowledge?
                </p>
                <div className="space-y-3">
                  {[
                    { id: "beginner", name: "Beginner", desc: "New to programming, learning basics" },
                    { id: "intermediate", name: "Intermediate", desc: "Know basics, need DSA practice" },
                    { id: "advanced", name: "Advanced", desc: "Comfortable with DSA, targeting top companies" },
                  ].map((opt) => (
                    <Button
                      key={opt.id}
                      variant={data.preparation_level === opt.id ? "primary" : "outline"}
                      size="sm"
                      onClick={() => setField("preparation_level", opt.id)}
                      className="w-full text-left justify-start gap-3"
                    >
                      <div className="flex-1">
                        <span className="font-medium text-text-primary">{opt.name}</span>
                        <span className="text-xs text-text-muted block">{opt.desc}</span>
                      </div>
                      {data.preparation_level === opt.id && <CheckCircle size={14} className="text-primary" />}
                    </Button>
                  ))}
                </div>
              </div>
            </Card>
          )}

          {/* Language */}
          {step === "language" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  Which programming language do you want to focus on?
                </p>
                <div className="grid grid-cols-2 gap-3">
                  {LANGUAGES.map((lang) => (
                    <Button
                      key={lang.id}
                      variant={data.language === lang.id ? "primary" : "outline"}
                      size="sm"
                      onClick={() => setField("language", lang.id)}
                      className="w-full text-left justify-start gap-3 p-4"
                    >
                      <span className="text-2xl">{lang.emoji}</span>
                      <div className="flex-1">
                        <span className="font-medium text-text-primary">{lang.name}</span>
                        <span className="text-xs text-text-muted block">{lang.description}</span>
                      </div>
                      {data.language === lang.id && <CheckCircle size={14} className="text-primary" />}
                    </Button>
                  ))}
                </div>
              </div>
            </Card>
          )}

          {/* Companies */}
          {step === "companies" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  Which companies are you targeting? (Select all that apply)
                </p>
                <div className="grid grid-cols-3 gap-3">
                  {COMPANIES.map((c) => {
                    const selected = (data.companies || []).includes(c.id);
                    return (
                      <Button
                        key={c.id}
                        variant={selected ? "primary" : "outline"}
                        size="sm"
                        onClick={() => {
                          const companies = data.companies || [];
                          if (selected) {
                            setField("companies", companies.filter((x) => x !== c.id));
                          } else {
                            setField("companies", [...companies, c.id]);
                          }
                        }}
                        className="w-full text-left justify-start gap-3 p-4"
                      >
                        <div className="flex-1">
                          <span className="font-medium text-text-primary">{c.name}</span>
                          <span className="text-xs text-text-muted block">{c.description}</span>
                        </div>
                        {selected && <CheckCircle size={14} className="text-primary" />}
                      </Button>
                    );
                  })}
                </div>
              </div>
            </Card>
          )}

          {/* Deadline */}
          {step === "deadline" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  When is your placement assessment?
                </p>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {DEADLINE_OPTIONS.map((opt) => {
                    const selected = data.deadline_days === opt.days;
                    return (
                      <Button
                        key={opt.days}
                        variant={selected ? "primary" : "outline"}
                        size="sm"
                        onClick={() => setField("deadline_days", opt.days)}
                        className="w-full text-left justify-start gap-3 p-4"
                      >
                        <div className="flex-1">
                          <span className="font-medium text-text-primary">{opt.label}</span>
                          <span className="text-xs text-text-muted block">{opt.description}</span>
                        </div>
                        {selected && <CheckCircle size={14} className="text-primary" />}
                      </Button>
                    );
                  })}
                </div>
              </div>
            </Card>
          )}

          {/* Study time */}
          {step === "study_time" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  How much time can you study each day?
                </p>
                <div className="grid grid-cols-2 gap-3">
                  {STUDY_TIME_OPTIONS.map((opt) => {
                    const selected = data.study_time_minutes === opt.minutes;
                    return (
                      <Button
                        key={opt.minutes}
                        variant={selected ? "primary" : "outline"}
                        size="sm"
                        onClick={() => setField("study_time_minutes", opt.minutes)}
                        className="w-full text-left justify-start gap-3 p-4"
                      >
                        <div className="flex-1">
                          <span className="font-medium text-text-primary">{opt.label}</span>
                          {opt.recommended && <span className="text-xs bg-amber-500/10 text-amber-600 border border-amber-500/20 rounded px-2 py-0.5">Recommended</span>}
                        </div>
                        {selected && <CheckCircle size={14} className="text-primary" />}
                      </Button>
                    );
                  })}
                </div>
              </div>
            </Card>
          )}

          {/* Study days */}
          {step === "study_days" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  How many days per week can you study?
                </p>
                <div className="grid grid-cols-3 gap-3">
                  {STUDY_DAYS_OPTIONS.map((opt) => {
                    const selected = data.study_days_per_week === opt.days;
                    return (
                      <Button
                        key={opt.days}
                        variant={selected ? "primary" : "outline"}
                        size="sm"
                        onClick={() => setField("study_days_per_week", opt.days)}
                        className="w-full text-left justify-start gap-3 p-4"
                      >
                        <div className="flex-1">
                          <span className="font-medium text-text-primary">{opt.label}</span>
                          {opt.recommended && <span className="text-xs bg-amber-500/10 text-amber-600 border border-amber-500/20 rounded px-2 py-0.5">Recommended</span>}
                        </div>
                        {selected && <CheckCircle size={14} className="text-primary" />}
                      </Button>
                    );
                  })}
                </div>
              </div>
            </Card>
          )}

          {/* Previous prep */}
          {step === "previous_prep" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  Have you prepared for placements before?
                </p>
                <div className="space-y-3">
                  {[
                    { id: "none", name: "None", desc: "Starting from scratch" },
                    { id: "some", name: "Some", desc: "Basic DSA and aptitude covered" },
                    { id: "extensive", name: "Extensive", desc: "Completed multiple courses/mocks" },
                  ].map((opt) => (
                    <Button
                      key={opt.id}
                      variant={data.previous_prep === opt.id ? "primary" : "outline"}
                      size="sm"
                      onClick={() => setField("previous_prep", opt.id)}
                      className="w-full text-left justify-start gap-3"
                    >
                      <div className="flex-1">
                        <span className="font-medium text-text-primary">{opt.name}</span>
                        <span className="text-xs text-text-muted block">{opt.desc}</span>
                      </div>
                      {data.previous_prep === opt.id && <CheckCircle size={14} className="text-primary" />}
                    </Button>
                  ))}
                </div>
              </div>
            </Card>
          )}

          {/* Preferences */}
          {step === "preferences" && (
            <Card interactive={false} className="mb-6">
              <div className="p-6">
                <p className="text-sm text-text-secondary mb-6">
                  How do you learn best?
                </p>
                <div className="space-y-3">
                  {[
                    { id: "visual_learning", name: "Visual learning", desc: "Diagrams, animations, simulations" },
                    { id: "hands_on_coding", name: "Hands-on coding", desc: "Write code, debug, build" },
                    { id: "mock_interviews", name: "Mock interviews", desc: "Practice interview scenarios" },
                    { id: "aptitude_focus", name: "Aptitude focus", desc: "Quantitative and logical reasoning" },
                  ].map((opt) => {
                    const prefs = data.preferences || {};
                    const selected = !!prefs[opt.id];
                    return (
                      <Button
                        key={opt.id}
                        variant={selected ? "primary" : "outline"}
                        size="sm"
                        onClick={() => {
                          const newPrefs = { ...prefs, [opt.id]: !selected };
                          setField("preferences", newPrefs);
                        }}
                        className="w-full text-left justify-start gap-3 p-4"
                      >
                        <div className="flex-1">
                          <span className="font-medium text-text-primary">{opt.name}</span>
                          <span className="text-xs text-text-muted block">{opt.desc}</span>
                        </div>
                        {selected && <CheckCircle size={14} className="text-primary" />}
                      </Button>
                    );
                  })}
                </div>
              </div>
            </Card>
          )}

          {/* Complete */}
          {step === "complete" && (
            <Card interactive={false} tone="bounty" className="mb-6">
              <div className="p-8 text-center">
                <div className="text-5xl mb-4">✅</div>
                <h3 className="font-bold text-text-primary text-xl mb-2">All Set!</h3>
                <p className="text-sm text-text-secondary mb-6">
                  Your personalized journey is ready. Based on your profile,
                  we've created a custom roadmap with interactive laboratories,
                  daily missions, and company-targeted preparation.
                </p>
                <div className="space-y-3 mb-6">
                  <div className="flex items-center justify-between p-3 rounded-lg bg-surface border border-border">
                    <span className="text-xs text-text-muted">Target Company</span>
                    <span className="text-sm font-bold text-text-primary">
                      {(data.companies || [])[0] || "Not selected"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-3 rounded-lg bg-surface border border-border">
                    <span className="text-xs text-text-muted">Study Time</span>
                    <span className="text-sm font-bold text-text-primary">
                      {data.study_time_minutes || 60} min/day
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-3 rounded-lg bg-surface border border-border">
                    <span className="text-xs text-text-muted">Deadline</span>
                    <span className="text-sm font-bold text-text-primary">
                      {data.deadline_days || 60} days
                    </span>
                  </div>
                </div>
                <Button variant="primary" onClick={() => navigate("/today")} className="w-full">
                  <Rocket size={14} className="mr-2" /> Start Your Journey
                </Button>
              </div>
            </Card>
          )}

          <div className="flex justify-between mt-6">
            {stepIndex > 0 && (
              <Button variant="outline" size="sm" onClick={goPrev}>
                <ArrowLeft size={14} className="mr-2" /> Back
              </Button>
            )}
            {stepIndex < STEPS.length - 1 && isComplete() && (
              <Button variant="primary" size="sm" onClick={goNext} disabled={submitting}>
                {submitting ? "Saving..." : "Next"} <ChevronRight size={14} className="ml-2" />
              </Button>
            )}
            {stepIndex === STEPS.length - 1 && (
              <Button variant="primary" size="sm" onClick={submitOnboarding} disabled={submitting}>
                {submitting ? "Creating Journey..." : "Finish & Start"}
              </Button>
            )}
          </div>
        </motion.div>
      </div>
    </div>
  );
}
