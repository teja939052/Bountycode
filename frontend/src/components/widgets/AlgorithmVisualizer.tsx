import { useEffect, useState } from "react";
import { Play, Pause, SkipBack, SkipForward, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface AlgorithmStep {
  description: string;
  activeIndices: number[];
  array: number[];
  comparing?: [number, number];
  swapping?: [number, number];
}

interface AlgorithmVisualizerProps {
  skillId?: string;
  algorithmName: string;
  steps: AlgorithmStep[];
}

export default function AlgorithmVisualizer({
  skillId = "dsa.algorithm_viz",
  algorithmName = "Algorithm",
  steps = [],
}: AlgorithmVisualizerProps) {
  const [currentStep, setCurrentStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    if (!playing || currentStep >= steps.length - 1) return;
    const timer = window.setTimeout(() => setCurrentStep(i => Math.min(i + 1, steps.length - 1)), 750);
    return () => window.clearTimeout(timer);
  }, [playing, currentStep, steps.length]);
  useEffect(() => {
    if (currentStep >= steps.length - 1) setPlaying(false);
  }, [currentStep, steps.length]);
  const step = steps[currentStep];

  const handleNext = () => {
    if (currentStep < steps.length - 1) setCurrentStep(currentStep + 1);
  };

  const handlePrev = () => {
    if (currentStep > 0) setCurrentStep(currentStep - 1);
  };

  const handleReset = () => {
    setCurrentStep(0);
    setPlaying(false);
  };

  return (
    <Card tone="dsa" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-text-primary text-sm">{algorithmName}</h3>
          <span className="text-xs text-text-muted">{currentStep + 1} / {steps.length}</span>
        </div>
      </div>

      <div className="p-6">
        {/* Array visualization */}
        <div className="mb-6">
          {step && (
            <div className="flex items-end justify-center gap-1 h-32">
              {step.array.map((val, idx) => {
                const isActive = step.activeIndices.includes(idx);
                const isComparing = step.comparing?.includes(idx);
                const isSwapping = step.swapping?.includes(idx);
                return (
                  <div
                    key={idx}
                    className={`border rounded-t w-8 flex flex-col items-center justify-end transition-all duration-300 ${isSwapping ? "bg-rose-500/30 border-rose-500" : isComparing ? "bg-amber-500/30 border-amber-500" : isActive ? "bg-emerald-500/30 border-emerald-500" : "bg-white/10 border-border"}`}
                    style={{ height: `${Math.max(20, (val / 100) * 160)}px` }}

                  >
                    <span className="text-[10px] text-text-muted mt-1">{val}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Controls */}
        <div className="flex items-center gap-3 mb-6">
          <Button variant="ghost" size="sm" onClick={handlePrev} disabled={currentStep === 0}>
            <SkipBack size={14} /> Prev
          </Button>
          <Button variant={playing ? "secondary" : "primary"} size="sm" onClick={() => setPlaying(!playing)} disabled={currentStep >= steps.length - 1}>
            {playing ? <Pause size={14} /> : <Play size={14} />}
          </Button>
          <Button variant="primary" size="sm" onClick={handleNext} disabled={currentStep >= steps.length - 1}>
            Next <SkipForward size={14} />
          </Button>
          <Button variant="ghost" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>

        {/* Description */}
        {step && (
          <div className="p-4 rounded-lg bg-blue-500/5 border border-blue-500/20">
            <p className="text-sm text-text-primary">{step.description}</p>
          </div>
        )}
      </div>
    </Card>
  );
}
