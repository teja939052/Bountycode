import { useState, useCallback } from "react";
import { Play, Square, FastForward, SkipForward, Code2, Bug, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface CodeTracerProps {
  skillId?: string;
  code: string;
  language?: string;
  steps: Array<{ line: number; description: string; variables?: Record<string, any>; output?: string }>;
  onComplete?: (completed: boolean) => void;
}

export default function CodeTracer({
  skillId = "dsa.code_tracer",
  code,
  language = "python",
  steps = [],
  onComplete,
}: CodeTracerProps) {
  const [currentStep, setCurrentStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [completed, setCompleted] = useState(false);

  const step = steps[currentStep];

  const handleNext = useCallback(() => {
    if (currentStep < steps.length - 1) {
      setCurrentStep(currentStep + 1);
    } else {
      setCompleted(true);
      onComplete?.(true);
    }
  }, [currentStep, steps.length, onComplete]);

  const handlePrev = useCallback(() => {
    if (currentStep > 0) setCurrentStep(currentStep - 1);
  }, [currentStep]);

  const handleReset = useCallback(() => {
    setCurrentStep(0);
    setCompleted(false);
    setPlaying(false);
  }, []);

  return (
    <Card tone="programming" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-text-primary text-sm">Code Execution Tracer</h3>
          <span className="text-xs text-text-muted">{currentStep + 1} / {steps.length}</span>
        </div>
      </div>

      <div className="p-6">
        {/* Code panel */}
        <div className="mb-6">
          <div className="flex items-center gap-2 mb-3">
            <Code2 size={14} className="text-text-primary" />
            <span className="font-mono text-xs text-text-secondary">{language}</span>
          </div>
          <div className="bg-black/50 rounded-lg p-4 font-mono text-xs text-text-primary overflow-x-auto">
            {code.split("\n").map((line, idx) => {
              const isActive = step && step.line === idx + 1;
              return (
                <div key={idx} className={`flex items-start gap-2 ${isActive ? "bg-emerald-500/20" : ""}`}>
                  <span className={`w-8 text-right mr-2 text-xs ${isActive ? "text-emerald-400 font-bold" : "text-text-muted"}`}>
                    {idx + 1}
                  </span>
                  <span className={isActive ? "font-bold text-emerald-400" : "text-text-secondary"}>{line}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Controls */}
        <div className="flex items-center gap-3 mb-6">
          <Button variant="ghost" size="sm" onClick={handlePrev} disabled={currentStep === 0}>
            <SkipForward size={14} direction="left" /> Prev
          </Button>
          <Button variant={playing ? "secondary" : "primary"} size="sm" onClick={() => setPlaying(!playing)}>
            {playing ? <Square size={14} /> : <Play size={14} />}
          </Button>
          <Button variant="primary" size="sm" onClick={handleNext} disabled={completed}>
            Next <SkipForward size={14} />
          </Button>
          <Button variant="ghost" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>

        {/* Step description */}
        {step && (
          <div className="p-4 rounded-lg bg-blue-500/5 border border-blue-500/20 mb-6">
            <p className="text-sm text-text-primary">{step.description}</p>
          </div>
        )}

        {/* Variables */}
        {step && step.variables && Object.keys(step.variables).length > 0 && (
          <div className="mb-6">
            <h4 className="font-bold text-text-primary text-xs uppercase tracking-wider mb-2">Variables</h4>
            <div className="grid grid-cols-2 gap-2">
              {Object.entries(step.variables).map(([name, value]) => (
                <div key={name} className="p-2 rounded bg-white/5 border border-border">
                  <span className="text-xs font-mono text-text-secondary">{name}</span>
                  <span className="ml-2 text-xs text-text-primary font-mono">{String(value)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Output */}
        {step && step.output && (
          <div className="mb-6">
            <h4 className="font-bold text-text-primary text-xs uppercase tracking-wider mb-2">Output</h4>
            <div className="p-3 rounded bg-black/50 border border-border font-mono text-xs text-text-secondary">
              {step.output}
            </div>
          </div>
        )}

        {completed && (
          <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
            <span className="flex items-center gap-2 text-xs font-bold text-emerald-600">
              <CheckCircle2 size={14} /> Trace complete
            </span>
          </div>
        )}
      </div>
    </Card>
  );
}

function CheckCircle2({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12"></polyline>
    </svg>
  );
}
