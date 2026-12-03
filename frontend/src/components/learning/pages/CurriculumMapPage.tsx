"use client";

import { useState } from "react";
import { Card, CardGrid, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import { ChevronRight, Lock, CheckCircle2 } from "lucide-react";

/**
 * CurriculumMapPage — Page type 2: Curriculum map
 * Student experience: Explore concepts, prerequisites and demonstrated skills.
 * Reusable view within Today, Journey, Practice, Progress.
 */
interface CurriculumMapNode {
  id: string;
  title: string;
  concept: string;
  status: "locked" | "available" | "completed" | "current";
  prerequisites: string[];
  diamonds: number;
  est_minutes: number;
}

export interface CurriculumMapPageProps {
  language: string;
  domain: string;
  nodes: CurriculumMapNode[];
  onNodeSelect: (nodeId: string) => void;
  completedSkills: string[];
}

export function CurriculumMapPage({
  language,
  domain,
  nodes,
  onNodeSelect,
  completedSkills,
}: CurriculumMapPageProps) {
  const [selectedNode, setSelectedNode] = useState<string | null>(null);

  const isLocked = (node: CurriculumMapNode) =>
    node.status === "locked" ||
    (node.prerequisites.length > 0 &&
      !node.prerequisites.every((p) => completedSkills.includes(p)));

  return (
    <PageShell theme="focus" className="max-w-5xl mx-auto py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-text-primary">
          {domain} — Curriculum Map
        </h1>
        <p className="text-text-secondary">
          {nodes.length} concepts across {language}. Complete prerequisites to unlock the next.
        </p>
      </div>

      <div className="mb-8">
        <CardGrid cols={1} className="gap-3">
          {nodes.map((node) => {
            const locked = isLocked(node);
            const completed = completedSkills.includes(node.id);
            const isCurrent = selectedNode === node.id;
            return (
              <Card
                key={node.id}
                variant={completed ? "default" : locked ? "outlined" : "outlined"}
                padding="md"
                className={`cursor-pointer transition-all ${
                  completed
                    ? "border-brand-sky/50 bg-brand-sky/5"
                    : locked
                    ? "border-white/10 bg-white/5 opacity-60"
                    : isCurrent
                    ? "border-brand-sky bg-brand-sky/10"
                    : "hover:border-white/20 hover:bg-white/5"
                }`}
                onClick={() => (locked ? null : onNodeSelect(node.id))}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    {completed ? (
                      <CheckCircle2 className="w-5 h-5 text-brand-sky" />
                    ) : locked ? (
                      <Lock className="w-5 h-5 text-text-muted" />
                    ) : (
                      <div className="w-5 h-5 rounded-full border border-brand-sky" />
                    )}
                    <div>
                      <h3 className={`font-semibold text-sm ${
                        completed
                          ? "text-text-primary line-through/30"
                          : locked
                          ? "text-text-muted"
                          : "text-text-primary"
                      }`}>
                        {node.title}
                      </h3>
                      <p className="text-xs text-text-secondary">{node.concept}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="w-6 h-6 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold flex items-center justify-center">
                      {node.diamonds}
                    </span>
                    {locked && <Lock className="w-3 h-3 text-text-muted" />}
                  </div>
                </div>
                <div className="mt-2 text-xs text-text-secondary">
                  {node.prerequisites.length > 0
                    ? `Prereq: ${node.prerequisites.join(", ")}`
                    : "Ready to start"}
                </div>
              </Card>
            );
          })}
        </CardGrid>
      </div>

      {selectedNode && (
        <Card variant="outlined" padding="md" className="mt-6">
          <div className="flex items-start gap-3">
            <ChevronRight className="w-4 h-4 text-text-secondary shrink-0 mt-0.5" />
            <div>
              <p className="text-xs text-text-secondary uppercase tracking-wider mb-1">
                Selected concept
              </p>
              <p className="text-sm font-semibold text-text-primary">
                {nodes.find((n) => n.id === selectedNode)?.title ?? selectedNode}
              </p>
              <Button variant="outline" size="sm" onClick={() => setSelectedNode(null)}>
                Close
              </Button>
            </div>
          </div>
        </Card>
      )}
    </PageShell>
  );
}

export default CurriculumMapPage;
