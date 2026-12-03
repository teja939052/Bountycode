"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import { Folder, Play, CheckCircle2, Save } from "lucide-react";
import api from "@/services/api";

/**
 * ProjectStudioPage — Page type 9: Project studio
 * Student experience: Combine concepts into meaningful applications.
 */
export interface ProjectStudioPageProps {
  language: string;
  lessonId: string;
  projectData: {
    title: string;
    description: string;
    phases: Array<{
      title: string;
      tasks: string[];
      checklist: string[];
    }>;
    deliverables: string[];
    starterCode?: string;
  };
  onComplete: () => void;
}

export function ProjectStudioPage({
  language,
  lessonId,
  projectData,
  onComplete,
}: ProjectStudioPageProps) {
  const [currentPhase, setCurrentPhase] = useState(0);
  const [completedTasks, setCompletedTasks] = useState<Record<number, Set<number>>>({});
  const [code, setCode] = useState(projectData.starterCode || "");

  const phase = projectData.phases[currentPhase];
  const isPhaseComplete = () => {
    const done = completedTasks[currentPhase] || new Set();
    return phase.tasks.length > 0 && done.size >= phase.tasks.length;
  };

  const toggleTask = (phaseIdx: number, taskIdx: number) => {
    setCompletedTasks((prev) => {
      const newMap = { ...prev };
      const set = new Set(prev[phaseIdx] || []);
      if (set.has(taskIdx)) set.delete(taskIdx);
      else set.add(taskIdx);
      newMap[phaseIdx] = set;
      return newMap;
    });
  };

  const allPhasesComplete = projectData.phases.every((_, i) => {
    const done = completedTasks[i] || new Set();
    return done.size >= projectData.phases[i].tasks.length;
  });

  const getPhaseBorder = (isComplete: boolean, isCurrent: boolean) => {
    if (isComplete) return "border-brand-sky/30 bg-brand-sky/5";
    if (isCurrent) return "border-brand-sky bg-brand-sky/10";
    return "border-white/10";
  };

  const getPhaseProgressColor = (isComplete: boolean) =>
    isComplete ? "bg-brand-sky" : "bg-white/10";

  return (
    <PageShell theme="focus" className="max-w-5xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {projectData.title}
        </h1>
        <p className="text-text-secondary">{language} — Project Studio</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Code editor */}
        <div className="lg:col-span-7">
          <Card variant="outlined" padding="lg" className="h-full">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Folder className="w-5 h-5 text-text-secondary" />
                <h3 className="font-semibold text-text-primary">Project Code</h3>
              </div>
              <Button variant="outline" size="sm" onClick={() => {}}>
                <Save className="w-4 h-4" /> Save
              </Button>
            </div>
            <div className="rounded-lg bg-[#101820] border border-white/10 p-3 font-mono text-xs">
              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                className="w-full h-[400px] bg-transparent text-slate-100 outline-none resize-none font-mono text-xs"
                spellCheck="false"
              />
            </div>
          </Card>
        </div>

        {/* Right: Phases and deliverables */}
        <div className="lg:col-span-5">
          {/* Project phases */}
          <Card variant="default" padding="md" className="mb-4">
            <h4 className="font-semibold text-text-primary mb-4">Project Phases</h4>
            <div className="space-y-3">
              {projectData.phases.map((p, i) => {
                const done = (completedTasks[i] || new Set()).size;
                const total = p.tasks.length;
                const isComplete = done >= total;
                const isCurrent = i === currentPhase;
                const borderClass = getPhaseBorder(isComplete, isCurrent);
                return (
                  <div key={i} className={`rounded-lg border p-3 ${borderClass}`}>
                    <div className="flex items-center justify-between mb-2">
                      <h5 className={isComplete ? "font-semibold text-sm text-brand-sky" : "font-semibold text-sm text-text-primary"}>
                        {p.title}
                      </h5>
                      <span className={`text-[10px] font-bold ${isComplete ? "text-brand-sky" : "text-text-muted"}`}>
                        {done}/{total}
                      </span>
                    </div>
                    <div className="w-full bg-white/5 h-1.5 rounded-full mb-2 overflow-hidden">
                      <div
                        className={`h-full ${getPhaseProgressColor(isComplete)}`}
                        style={{ width: `${(done / total) * 100}%` }}
                      ></div>
                    </div>
                    <div className="space-y-1">
                      {p.tasks.map((task, ti) => {
                        const taskDone = (completedTasks[i] || new Set()).has(ti);
                        return (
                          <div key={ti} className="flex items-center gap-2">
                            <input
                              type="checkbox"
                              checked={taskDone}
                              onChange={() => toggleTask(i, ti)}
                              className="w-4 h-4 rounded border-white/30 text-brand-sky"
                              disabled={isComplete}
                            />
                            <span className={taskDone ? "text-xs text-text-muted line-through" : "text-xs text-text-secondary"}>
                              {task}
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Deliverables */}
          <Card variant="outlined" padding="md" className="mb-4">
            <h4 className="font-semibold text-text-primary mb-3">Deliverables</h4>
            <ul className="space-y-2">
              {projectData.deliverables.map((d, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-text-secondary">
                  <span className="w-4 h-4 rounded-full bg-white/10 text-[10px] font-bold shrink-0 flex items-center justify-center">
                    \u25A1
                  </span>
                  {d}
                </li>
              ))}
            </ul>
          </Card>

          {/* Complete */}
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              if (allPhasesComplete) {
                onComplete();
              }
            }}
            disabled={!allPhasesComplete}
            className="w-full"
          >
            {allPhasesComplete ? "Submit Project" : "Complete all phases first"}
          </Button>
        </div>
      </div>
    </PageShell>
  );
}

export default ProjectStudioPage;
