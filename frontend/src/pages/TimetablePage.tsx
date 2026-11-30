import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, Clock, Calendar, Play, CheckCircle, Brain,
  BookOpen, Shield, BarChart3, RefreshCw, Target
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

type TimetableBlock = {
  id: string;
  title: string;
  type: "learning" | "practice" | "assessment" | "revision" | "mission";
  startTime: string;
  endTime: string;
  duration: number;
  skillId?: string;
  skillName?: string;
  completed: boolean;
};

export default function TimetablePage() {
  const navigate = useNavigate();
  const [date, setDate] = useState(new Date().toISOString().split("T")[0]);
  const [timetable, setTimetable] = useState<TimetableBlock[]>([]);
  const [loading, setLoading] = useState(true);
  const [totalStudyTime, setTotalStudyTime] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const init = async () => {
      try {
        setLoading(true);
        // Generate a sample timetable based on the daily plan
        const plan = await api.adaptive.getDailyPlan();
        const data = plan?.data ?? plan ?? {};
        const missions = data.missions || data.tasks || [];

        const blocks: TimetableBlock[] = [];
        let hour = 9;
        let minute = 0;

        missions.forEach((mission: any, idx: number) => {
          const duration = mission.estimated_minutes || 25;
          const startHour = hour + Math.floor(minute / 60);
          const startMin = minute % 60;
          const endMin = minute + duration;
          const endHour = startHour + Math.floor(endMin / 60);
          const endMinFinal = endMin % 60;

          blocks.push({
            id: `block-${idx}`,
            title: mission.title || "Learning Task",
            type: mission.type || "learning",
            startTime: `${String(startHour).padStart(2, "0")}:${String(startMin).padStart(2, "0")}`,
            endTime: `${String(endHour).padStart(2, "0")}:${String(endMinFinal).padStart(2, "0")}`,
            duration,
            skillId: mission.skillId,
            skillName: mission.skillName || mission.title,
            completed: false,
          });

          hour = endHour;
          minute = endMinFinal;
        });

        setTimetable(blocks);
        setTotalStudyTime(blocks.reduce((sum, b) => sum + b.duration, 0));
      } catch {
        // Use default timetable
        setTimetable([
          {
            id: "block-1",
            title: "Variables & Assignment",
            type: "learning",
            startTime: "09:00",
            endTime: "09:25",
            duration: 25,
            skillId: "coding.variables",
            skillName: "Variables & Assignment",
            completed: false,
          },
          {
            id: "block-2",
            title: "Two Pointers",
            type: "practice",
            startTime: "09:25",
            endTime: "09:50",
            duration: 25,
            skillId: "dsa.two_pointers",
            skillName: "Two Pointers",
            completed: false,
          },
          {
            id: "block-3",
            title: "Percentage Change",
            type: "assessment",
            startTime: "09:50",
            endTime: "10:05",
            duration: 15,
            skillId: "aptitude.percentage_fundamentals",
            skillName: "Percentage Fundamentals",
            completed: false,
          },
        ]);
        setTotalStudyTime(65);
      } finally {
        setLoading(false);
      }
    };
    init();
    return () => {};
  }, [date]);

  const toggleComplete = (id: string) => {
    setTimetable((prev) =>
      prev.map((b) =>
        b.id === id ? { ...b, completed: !b.completed } : b
      )
    );
  };

  const completedCount = timetable.filter((b) => b.completed).length;

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        <div className="w-10 h-10 rounded-full border-4 border-primary border-t-transparent rounded-full animate-spin mb-4" />
        <p className="text-sm text-text-muted">Loading timetable…</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas">
      <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" onClick={() => navigate("/today")}>
            <ArrowLeft size={16} className="mr-2" /> Back to Today
          </Button>
          <div className="flex items-center gap-4">
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              className="text-xs px-2 py-1 rounded-lg border border-border bg-white"
            />
            <span className="text-xs font-bold text-text-muted">
              {totalStudyTime} min today
            </span>
          </div>
        </div>
      </header>

      <div className="px-6 py-8">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-4xl mx-auto"
        >
          {/* Progress header */}
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-bold text-text-primary text-xl">Today's Timetable</h2>
                  <p className="text-xs text-text-muted">
                    {new Date(date).toLocaleDateString(undefined, { weekday: "long", year: "numeric", month: "long", day: "numeric" })}
                  </p>
                </div>
                <div className="text-right">
                  <div className="text-2xl font-bold text-text-primary">{completedCount}/{timetable.length}</div>
                  <p className="text-xs text-text-muted">blocks completed</p>
                </div>
              </div>
              <div className="h-2 bg-surface rounded-full overflow-hidden mb-3">
                <div className={`h-full bg-primary transition-all duration-700 ease-out`} style={{ width: `${timetable.length > 0 ? (completedCount / timetable.length) * 100 : 0}%` }} />
              </div>
              <div className="flex items-center gap-4 text-xs text-text-muted">
                <span>{totalStudyTime} min planned</span>
                <Clock size={14} className="text-primary" />
                <span>{completedCount} of {timetable.length} done</span>
                <CheckCircle size={14} className="text-emerald-600" />
              </div>
            </div>
          </Card>

          {/* Timetable blocks */}
          <div className="space-y-3">
            {timetable.map((block) => (
              <Card
                key={block.id}
                interactive={true}
                tone={block.completed ? "default" : block.type === "assessment" ? "coral" : "default"}
                onClick={() => toggleComplete(block.id)}
                className={`cursor-pointer ${block.completed ? "opacity-75" : "opacity-100"} transition-opacity`}
              >
                <div className="p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className={`text-[10px] font-bold tracking-wider uppercase ${
                          block.type === "assessment" ? "text-coral-600" :
                          block.type === "practice" ? "text-primary-600" :
                          "text-text-muted"
                        }`}>
                          {block.type.charAt(0).toUpperCase() + block.type.slice(1)}
                        </span>
                        <span className="text-xs text-text-muted">{block.duration} min</span>
                      </div>
                      <h4 className="font-bold text-text-primary text-sm">{block.title}</h4>
                      {block.skillName && (
                        <p className="text-xs text-text-muted">{block.skillName}</p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`text-[10px] font-bold px-2 py-1 rounded ${
                        block.completed
                          ? "bg-emerald-500/10 text-emerald-600 border-emerald-500/20"
                          : "bg-surface text-text-muted border border-border"
                      }`}>
                        {block.completed ? "Done" : "Pending"}
                      </span>
                      <Play size={14} className="text-primary" />
                    </div>
                  </div>
                  <div className="flex items-center gap-2 mt-2 text-xs text-text-muted">
                    <Clock size={12} />
                    <span>{block.startTime} - {block.endTime}</span>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  );
}
