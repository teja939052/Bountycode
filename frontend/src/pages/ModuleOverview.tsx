import { useState, useEffect } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import {
  Code2, Play, Sparkles, Terminal, Database, Search, ChevronRight,
  ArrowLeft, Clock, Trophy, Target, Flame, Award
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface LessonItem {
  id: string;
  title: string;
  type: string;
  difficulty: string;
  est_minutes: number;
  xp_reward: number;
  skills_taught: string[];
}

interface ModuleOverviewProps {
  skillId: string;
}

export default function ModuleOverview({ skillId }: ModuleOverviewProps) {
  const [lessons, setLessons] = useState<LessonItem[]>([]);
  const [moduleInfo, setModuleInfo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.lessons.list(skillId).then((data: any) => {
      const lessons = Array.isArray(data) ? data : data?.lessons || [];
      setLessons(lessons);
      setModuleInfo({
        name: skillId.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase()),
        description: `Master ${skillId} through guided lessons and practice`,
        current_total: lessons.length,
        question_target: lessons.length,
        coverage_percent: 0,
      });
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [skillId]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-text-primary">
            {moduleInfo?.name || skillId.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase())}
          </h1>
          <p className="text-text-secondary mt-2">
            {moduleInfo?.description || `Master ${skillId} through guided lessons and practice`}
          </p>
        </div>
        <Link to="/learn">
          <Button variant="ghost" size="sm">
            <ArrowLeft size={14} /> Back to Subjects
          </Button>
        </Link>
      </div>

      {moduleInfo && (
        <div className="grid grid-cols-4 gap-4 mb-8">
          <Card className="p-4">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider mb-1">Total Lessons</div>
            <div className="text-2xl font-bold text-text-primary">{moduleInfo.current_total}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider mb-1">Target</div>
            <div className="text-2xl font-bold text-text-primary">{moduleInfo.question_target}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider mb-1">Coverage</div>
            <div className="text-2xl font-bold text-text-primary">{moduleInfo.coverage_percent}%</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider mb-1">Est. Time</div>
            <div className="text-2xl font-bold text-text-primary">
              {(moduleInfo.current_total * 15)} min
            </div>
          </Card>
        </div>
      )}

      <div className="space-y-4">
        {lessons.length === 0 ? (
          <Card className="text-center py-12">
            <div className="w-16 h-16 rounded-full bg-surface-elevated flex items-center justify-center mx-auto mb-4">
              <Code2 size={32} className="text-text-muted" />
            </div>
            <h3 className="font-bold text-text-primary mb-2">No lessons available</h3>
            <p className="text-text-secondary text-sm">Lessons for this module are being prepared.</p>
          </Card>
        ) : (
          lessons.map((lesson) => (
            <Card
              key={lesson.id}
              interactive={true}
              className="group hover:bg-surface-elevated/50 transition-colors cursor-pointer"
              onClick={() => navigate(`/learn/lesson/${lesson.id}`)}
            >
              <div className="p-6">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center ${getDifficultyColor(lesson.difficulty)}`}>
                      <span className="text-[10px] font-bold text-white">{lesson.difficulty.charAt(0).toUpperCase()}</span>
                    </div>
                    <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                      {lesson.type}
                    </span>
                  </div>
                  <span className="text-xs text-text-muted">
                    <Clock size={14} className="mr-1" /> {lesson.est_minutes} min
                  </span>
                </div>
                <h3 className="font-bold text-text-primary text-base mb-1">{lesson.title}</h3>
                <p className="text-xs text-text-secondary mb-4 line-clamp-2">
                  {lesson.skills_taught.slice(0, 3).join(", ")}
                </p>
                <div className="flex items-center justify-between">
                  <Button variant="outline" size="sm" className="flex-1" onClick={(e) => {
                    e.stopPropagation();
                    navigate(`/learn/lesson/${lesson.id}`);
                  }}>
                    <Play size={14} className="mr-2" /> Start
                  </Button>
                  <div className="text-xs font-bold text-text-primary">
                    <Trophy size={14} className="mr-1" /> {lesson.xp_reward} XP
                  </div>
                </div>
              </div>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}

function getDifficultyColor(difficulty: string): string {
  switch (difficulty) {
    case "beginner": return "bg-emerald-500/20 text-emerald-600 border border-emerald-500/30";
    case "intermediate": return "bg-amber-500/20 text-amber-600 border border-amber-500/30";
    case "advanced": return "bg-rose-500/20 text-rose-600 border border-rose-500/30";
    default: return "bg-surface-elevated text-text-muted border border-border";
  }
}
