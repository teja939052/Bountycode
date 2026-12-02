import { useState } from "react";
import { Share2, Code2, Play } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface GraphVisualizerProps {
  skillId?: string;
  nodes: Array<{ id: string; label: string }>;
  edges: Array<{ from: string; to: string; weight?: number }>;
  traversal: string[];
}

export default function GraphVisualizer({
  skillId = "dsa.graph_viz",
  nodes = [],
  edges = [],
  traversal = [],
}: GraphVisualizerProps) {
  return (
    <Card tone="dsa" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Graph Visualizer</h3>
      </div>

      <div className="p-6">
        {/* Graph canvas */}
        <div className="h-64 flex items-center justify-center border border-border rounded-lg bg-black/10 relative mb-6">
          {/* Nodes */}
          {nodes.map((node) => {
            const angle = (nodes.indexOf(node) / nodes.length) * 2 * Math.PI;
            const radius = 80;
            const x = 150 + Math.cos(angle) * radius;
            const y = 100 + Math.sin(angle) * radius;
            const isVisited = traversal.includes(node.id);
            return (
              <div
                key={node.id}
                className={`absolute w-12 h-12 rounded-full flex items-center justify-center text-[10px] font-bold border transform translate-x-[${x}px] translate-y-[${y}px] ${
                  isVisited
                    ? "bg-emerald-500/20 border-emerald-500 text-emerald-600"
                    : "bg-white/5 border-border/30 text-text-secondary"
                }`}
              >
                {node.label}
              </div>
            );
          })}
          {/* Edges */}
          {edges.map((edge, idx) => {
            const fromNode = nodes.find((n) => n.id === edge.from);
            const toNode = nodes.find((n) => n.id === edge.to);
            if (!fromNode || !toNode) return null;
            const fromIdx = nodes.indexOf(fromNode);
            const toIdx = nodes.indexOf(toNode);
            const fromAngle = (fromIdx / nodes.length) * 2 * Math.PI;
            const toAngle = (toIdx / nodes.length) * 2 * Math.PI;
            const radius = 80;
            const x1 = 150 + Math.cos(fromAngle) * radius;
            const y1 = 100 + Math.sin(fromAngle) * radius;
            const x2 = 150 + Math.cos(toAngle) * radius;
            const y2 = 100 + Math.sin(toAngle) * radius;
            return (
              <line
                key={idx}
                x1={x1 + 6}
                y1={y1 + 6}
                x2={x2 - 6}
                y2={y2 - 6}
                stroke={traversal.includes(edge.from) && traversal.includes(edge.to) ? "emerald-500" : "border"}
                strokeWidth={2}
              />
            );
          })}
        </div>

        {/* Legend */}
        <div className="flex items-center gap-4 text-[10px] text-text-muted">
          <span className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-emerald-500/20 border border-emerald-500" />
            Visited
          </span>
          <span className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-white/5 border border-border/30" />
            Unvisited
          </span>
        </div>
      </div>
    </Card>
  );
}
