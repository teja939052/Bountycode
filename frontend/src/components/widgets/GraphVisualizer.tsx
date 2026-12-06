import { Card } from "@/components/design-system/Card";

interface GraphVisualizerProps {
  skillId?: string;
  nodes: Array<{ id: string; label: string }>;
  edges: Array<{ from: string; to: string; weight?: number }>;
  traversal: string[];
}

export default function GraphVisualizer({ nodes = [], edges = [], traversal = [] }: GraphVisualizerProps) {
  const visited = new Set(traversal);
  const radius = Math.max(68, nodes.length * 13);
  const center = radius + 40;
  const extent = center * 2;
  const points = new Map(nodes.map((node, index) => {
    const angle = index / nodes.length * Math.PI * 2 - Math.PI / 2;
    return [node.id, { x: center + Math.cos(angle) * radius, y: center + Math.sin(angle) * radius }] as const;
  }));
  return (
    <Card tone="dsa" interactive={false} className="max-w-2xl mx-auto">
      <div className="border-b border-border bg-surface-elevated px-6 py-4">
        <h3 className="text-sm font-bold text-text-primary">Graph Visualizer</h3>
      </div>
      <div className="p-4 sm:p-6">
        <div className="mb-5 overflow-hidden rounded-lg border border-border bg-white">
          {nodes.length === 0 ? <p className="p-6 text-sm text-text-muted">No nodes to display.</p> :
            <svg viewBox={`0 0 ${extent} ${extent}`} role="img" aria-label={`Graph with ${nodes.length} nodes; ${nodes.filter(n => visited.has(n.id)).length} visited`} className="mx-auto block w-full max-w-lg">
              {edges.map((edge, index) => {
                const from = points.get(edge.from), to = points.get(edge.to);
                if (!from || !to) return null;
                const active = visited.has(edge.from) && visited.has(edge.to);
                return <g key={index}>
                  {edge.from === edge.to ? <circle cx={from.x + 17} cy={from.y - 17} r="14" fill="none" stroke={active ? "#166534" : "#64748b"} strokeWidth="2" /> :
                    <line x1={from.x} y1={from.y} x2={to.x} y2={to.y} stroke={active ? "#166534" : "#64748b"} strokeWidth="2" />}
                  {edge.weight != null && <text x={(from.x + to.x) / 2} y={(from.y + to.y) / 2 - 7} fontSize="11" fill="#334155" textAnchor="middle" paintOrder="stroke" stroke="#ffffff" strokeWidth="3">{edge.weight}</text>}
                </g>;
              })}
              {nodes.map(node => {
                const p = points.get(node.id)!;
                const active = visited.has(node.id);
                return <g key={node.id}><title>{node.label}{active ? " (visited)" : " (unvisited)"}</title>
                  <circle cx={p.x} cy={p.y} r="19" fill={active ? "#dcfce7" : "#f8fafc"} stroke={active ? "#166534" : "#64748b"} strokeWidth="2" />
                  <text x={p.x} y={p.y} dy=".35em" fontSize="11" fontWeight="600" textAnchor="middle" fill={active ? "#14532d" : "#334155"}>{node.label.length > 6 ? node.label.slice(0, 5) + "…" : node.label}</text>
                </g>;
              })}
            </svg>}
        </div>
        <div className="flex flex-wrap gap-4 text-xs text-text-muted">
          <span className="flex items-center gap-2"><span className="h-3 w-3 rounded-full border border-green-800 bg-green-100" />Visited</span>
          <span className="flex items-center gap-2"><span className="h-3 w-3 rounded-full border border-slate-500 bg-slate-50" />Unvisited</span>
        </div>
      </div>
    </Card>
  );
}
