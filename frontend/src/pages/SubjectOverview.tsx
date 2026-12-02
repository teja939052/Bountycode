import { useState, useEffect } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import {
  BookOpen, Code2, Layers, Play, Sparkles, Terminal, Database,
  Search, ChevronRight, ArrowLeft, Grid
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface SkillArea {
  skill_id: string;
  name: string;
  description: string;
  question_target: number;
  current_total: number;
  coverage_percent: number;
  difficulty_distribution: Record<string, number>;
}

interface SubjectOverviewProps {
  subjectKey: string;
}

export default function SubjectOverview({ subjectKey }: SubjectOverviewProps) {
  const [skillAreas, setSkillAreas] = useState<SkillArea[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.lessons.list(subjectKey).then((data: any) => {
      const areas = data?.curriculum || data?.skill_areas || [];
      setSkillAreas(Array.isArray(areas) ? areas : Object.values(areas));
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [subjectKey]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-text-primary">{subjectKey.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase())}</h1>
        <p className="text-text-secondary mt-2">Select a skill area to begin learning</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {skillAreas.map((area) => (
          <Card
            key={area.skill_id}
            interactive={true}
            className="group hover:bg-surface-elevated/50 transition-colors cursor-pointer"
            onClick={() => navigate(`/learn/module/${area.skill_id}`)}
          >
            <div className="p-6">
              <div className="flex items-center justify-between mb-3">
                <div className="w-12 h-12 rounded-lg bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
                  <Grid size={24} className="text-primary" />
                </div>
                <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                  {area.coverage_percent}% covered
                </span>
              </div>
              <h3 className="font-bold text-text-primary text-lg mb-2">{area.name}</h3>
              <p className="text-xs text-text-secondary mb-4 line-clamp-2">{area.description}</p>
              <div className="flex items-center gap-2 text-xs text-text-muted mb-4">
                <Layers size={14} className="mr-1" />
                <span>{area.current_total} / {area.question_target} lessons</span>
              </div>
              <div className="w-full bg-surface-elevated rounded-full h-1.5 mb-3 overflow-hidden">
                <div
                  className="bg-primary h-full rounded-full"
                  style={{ width: `${Math.min(100, area.coverage_percent)}%` }}
                />
              </div>
              <Button variant="outline" size="sm" className="w-full" onClick={(e) => {
                e.stopPropagation();
                navigate(`/learn/module/${area.skill_id}`);
              }}>
                <ChevronRight size={14} className="mr-2" /> Start Learning
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
