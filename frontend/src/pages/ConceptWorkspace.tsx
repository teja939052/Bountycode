import { useState, useEffect, Suspense } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import {
  ArrowLeft, CheckCircle2, Play, Lightbulb, BookOpen, Terminal,
  Code2, Eye, RotateCcw, Sparkles
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";
import { WIDGET_REGISTRY, getWidget } from "@/components/widgets/widgetRegistry";

interface LessonStep {
  id: string;
  step_type: string;
  title: string;
  content?: string;
  visual?: string;
  instruction?: string;
  prompt?: string;
  options?: Array<{ id: string; text: string; correct?: boolean }>;
  correct_index?: number;
  explanation?: string;
  starter_code?: string;
  code?: string;
  expected_output?: string;
  widget_id?: string;
  hints?: string[];
  misconception_feedback?: Record<string, string>;
}

interface LessonContent {
  id: string;
  slug: string;
  title: string;
  concept: string;
  mental_model: string;
  canonical_skill: string;
  estimated_minutes: number;
  steps: LessonStep[];
}

interface ConceptWorkspaceProps {
  lessonId: string;
}

export default function ConceptWorkspace({ lessonId }: ConceptWorkspaceProps) {
  const [lesson, setLesson] = useState<LessonContent | null>(null);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [stepResults, setStepResults] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const currentStep = lesson?.steps[currentStepIndex];
  const isLastStep = currentStepIndex >= (lesson?.steps.length || 0) - 1;

  useEffect(() => {
    api.lessons.get(lessonId).then((data: any) => {
      setLesson(data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [lessonId]);

  const handleStepComplete = (result: any) => {
    setStepResults(prev => ({
      ...prev,
      [currentStep?.id || currentStepIndex]: result,
    }));
    if (!isLastStep) {
      setCurrentStepIndex(prev => prev + 1);
    }
  };

  const WidgetComponent = currentStep?.widget_id
    ? getWidget(currentStep.widget_id)?.component
    : null;

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (!lesson) {
    return (
      <Card className="text-center py-12">
        <BookOpen size={48} className="mx-auto text-text-muted mb-4" />
        <h3 className="font-bold text-text-primary mb-2">Lesson not found</h3>
        <Button variant="outline" onClick={() => navigate("/learn")}>
          <ArrowLeft size={14} className="mr-2" /> Back to Learning
        </Button>
      </Card>
    );
  }

  const progress = ((currentStepIndex) / lesson.steps.length) * 100;

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <Link to="/learn">
            <Button variant="ghost" size="sm">
              <ArrowLeft size={14} /> Back
            </Button>
          </Link>
          <h1 className="text-2xl font-bold text-text-primary mt-2">{lesson.title}</h1>
          <p className="text-text-secondary text-sm">{lesson.concept}</p>
        </div>
        <div className="text-right">
          <div className="text-xs font-bold text-text-muted mb-1">Progress</div>
          <div className="w-32 bg-surface-elevated rounded-full h-2 overflow-hidden">
            <div className="bg-primary h-full rounded-full" style={{ width: `${progress}%` }} />
          </div>
          <div className="text-xs text-text-secondary">
            {currentStepIndex + 1} / {lesson.steps.length}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main content */}
        <div className="lg:col-span-2 space-y-6">
          {lesson.steps.map((step, idx) => (
            <Card
              key={step.id}
              className={`p-6 ${idx === currentStepIndex ? 'bg-surface-elevated border-primary/30' : 'bg-white/5 border-border/50'}`}
            >
              {idx < currentStepIndex && (
                <div className="flex items-center gap-2 mb-4">
                  <CheckCircle2 size={16} className="text-emerald-600" />
                  <span className="text-xs font-bold text-emerald-600">Completed</span>
                </div>
              )}
              {idx === currentStepIndex && (
                <div className="flex items-center gap-2 mb-4">
                  <Play size={16} className="text-primary animate-pulse" />
                  <span className="text-xs font-bold text-text-primary">Current Step</span>
                </div>
              )}

              <h3 className="font-bold text-text-primary text-lg mb-3">{step.title}</h3>

              {step.content && (
                <div className="prose prose-sm text-text-secondary mb-4 max-w-none">
                  {step.content}
                </div>
              )}

              {step.instruction && (
                <div className="p-3 rounded bg-blue-500/5 border border-blue-500/20 mb-4">
                  <p className="text-sm text-text-primary">{step.instruction}</p>
                </div>
              )}

              {step.code && (
                <div className="bg-black/50 border border-border rounded-lg p-4 font-mono text-xs text-text-primary overflow-x-auto mb-4">
                  {step.code}
                </div>
              )}

              {idx === currentStepIndex && WidgetComponent && (
                <div className="mt-6">
                  <Suspense fallback={<div className="h-48 animate-pulse bg-surface-elevated rounded-lg" />}>
                    <WidgetComponent
                      skillId={lesson.canonical_skill}
                      step={step}
                      onComplete={handleStepComplete}
                    />
                  </Suspense>
                </div>
              )}

              {idx === currentStepIndex && !WidgetComponent && (
                <div className="p-4 rounded bg-surface-elevated border border-border">
                  <p className="text-sm text-text-secondary">
                    {step.explanation || "Read the content above and proceed to the next step."}
                  </p>
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => handleStepComplete({ completed: true })}
                  >
                    Mark Complete <ChevronRight size={14} />
                  </Button>
                </div>
              )}

              {idx > currentStepIndex && (
                <div className="text-xs text-text-muted">
                  Locked — complete previous steps to unlock
                </div>
              )}
            </Card>
          ))}
        </div>

        {/* Sidebar */}
        <div className="lg:col-span-1 space-y-6">
          <Card className="p-6">
            <h3 className="font-bold text-text-primary text-sm mb-4">Lesson Overview</h3>
            <p className="text-xs text-text-secondary mb-4">{lesson.mental_model}</p>
            <div className="space-y-3">
              <div className="flex items-center justify-between py-2 border-b border-border/50">
                <span className="text-xs text-text-secondary">Estimated Time</span>
                <span className="text-xs font-mono text-text-primary">{lesson.estimated_minutes} min</span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-border/50">
                <span className="text-xs text-text-secondary">Skill</span>
                <span className="text-xs font-mono text-text-primary">{lesson.canonical_skill}</span>
              </div>
              <div className="flex items-center justify-between py-2">
                <span className="text-xs text-text-secondary">Steps</span>
                <span className="text-xs font-mono text-text-primary">{lesson.steps.length}</span>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <h3 className="font-bold text-text-primary text-sm mb-4">Next Steps</h3>
            {isLastStep ? (
              <div className="text-center py-4">
                <Button variant="primary" className="w-full" onClick={() => navigate("/learn")}>
                  <Trophy size={14} className="mr-2" /> Complete Lesson
                </Button>
              </div>
            ) : (
              <Button variant="outline" className="w-full" onClick={() => setCurrentStepIndex(currentStepIndex + 1)}>
                <ChevronRight size={14} className="mr-2" /> Next Step
              </Button>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}

function ChevronRight({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="9 18 15 12 9 6"></polyline>
    </svg>
  )
}

function Trophy({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M9 12l2 2 4-4"></path>
      <path d="M20 8.7V21H4V8.7L9 3L20 8.7Z"></path>
    </svg>
  )
}
