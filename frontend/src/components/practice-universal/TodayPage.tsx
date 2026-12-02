/**
 * Today Page - Session 2
 * 
 * Personalized today's study plan with clear next action,
 * daily tasks, open repairs, due revision, and time estimates.
 * Uses the canonical orchestrator via the journey/study API.
 */

import { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import { ArrowRight, Clock, CheckCircle, Bot, Sparkles, Play, RefreshCw } from "lucide-react";
import api from "@/services/api";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";

export default function TodayPage() {
  const reduced = useReducedMotion();
  const [plan, setPlan] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [completedTasks, setCompletedTasks] = useState<Set<string>>(new Set());

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      setError("");
      try {
        const data = await api.journey.getToday();
        if (!cancelled) setPlan(data);
      } catch (err: any) {
        setError(err.message || "Failed to load today's plan");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => { cancelled = true; };
  }, []);

  const tasks = plan?.tasks || [];
  const totalMinutes = plan?.total_estimated_minutes || 0;
  const nextAction = plan?.next_action;
  const completedCount = Array.from(completedTasks).length;

  const handleTaskComplete = useCallback(async (taskId: string, taskType: string) => {
    setCompletedTasks((prev) => new Set([...prev, taskId]));
    try {
      await api.journey.recordActivity({
        attempt_id: `task-${taskId}-${Date.now()}`,
        activity_type: taskType,
        action: "complete",
        activity_data: { task_id: taskId },
      });
    } catch (err) {
      console.error(err);
    }
  }, []);

  const handleTaskClick = useCallback((task: any) => {
    if (task.type === "lesson") {
      window.location.href = `/lesson/${task.id}`;
    } else if (task.type === "practice" || task.type === "repair") {
      window.location.href = `/solve/${task.id}`;
    } else if (task.type === "assessment") {
      window.location.href = `/mock-oa`;
    }
  }, []);

  return (
    <div className="min-h-screen bg-canvas py-6 px-4 md:px-8">
      <div className="max-w-5xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-text-primary mb-1">Today</h1>
            <p className="text-sm text-text-muted">
              Your personalized study plan for today
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" onClick={() => { setLoading(true); window.location.reload(); }}>
              <RefreshCw size={14} className="mr-2" />
              Refresh
            </Button>
          </div>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-xl border border-brand-coral/20 bg-brand-coral-pale text-sm text-brand-coral">
            {error}
          </div>
        )}

        {/* Today's overview */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Today's Tasks</div>
            <div className="text-3xl font-bold text-text-primary mt-2">{tasks.length}</div>
          </div>
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Completed</div>
            <div className="text-3xl font-bold text-emerald-600 mt-2">{completedCount}</div>
          </div>
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Est. Time</div>
            <div className="text-3xl font-bold text-text-primary mt-2">{totalMinutes} min</div>
          </div>
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Progress</div>
            <div className="text-3xl font-bold text-text-primary mt-2">
              {tasks.length > 0 ? Math.round((completedCount / tasks.length) * 100) : 0}%
            </div>
          </div>
        </div>

        {/* Next Action */}
        <motion.div
          initial={reduced ? {} : { opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <Card interactive={false} tone="boss" className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted mb-1">
                  <Play size={14} />
                  Your Next Action
                </div>
                <h3 className="font-bold text-text-primary text-lg">{nextAction?.title || "Start your first task"}</h3>
                <p className="text-sm text-brand-muted mt-1">
                  {nextAction?.description || "Begin with your highest priority task to build momentum."}
                </p>
              </div>
              <div className="text-right">
                <span className={`text-xs font-bold ${nextAction?.priority === "high" ? "text-brand-coral" : "text-brand-secondary"}`}>
                  {nextAction?.priority?.charAt(0).toUpperCase() + nextAction?.priority?.slice(1)} Priority
                </span>
              </div>
            </div>
            <Button
              variant="primary"
              size="sm"
              onClick={() => handleTaskClick(nextAction)}
              className="mt-4"
            >
              <ArrowRight size={14} className="mr-2" />
              Start {nextAction?.title?.split(" ")[0] || "Task"}
            </Button>
          </Card>
        </motion.div>

        {/* Daily Tasks */}
        <div className="mb-8">
          <h3 className="text-lg font-bold text-text-primary mb-4 flex items-center gap-2">
            <Clock size={18} />
            Today's Study Plan
          </h3>
          <div className="space-y-3">
            {tasks.length === 0 && !loading && (
              <Card interactive={false} className="text-center py-12">
                <div className="flex flex-col items-center gap-3">
                  <Sparkles size={48} className="text-brand-muted" />
                  <h3 className="font-bold text-text-primary">No tasks scheduled</h3>
                  <p className="text-sm text-text-muted">
                    Complete onboarding to receive your personalized daily plan.
                  </p>
                </div>
              </Card>
            )}
            {tasks.map((task: any) => (
              <Card
                key={task.id}
                interactive={true}
                tone="default"
                className={`group cursor-pointer transition-colors hover:border-brand-primary/30 ${
                  completedTasks.has(task.id) ? "border-emerald-200 bg-emerald-50/20" : ""
                }`}
                onClick={() => handleTaskClick(task)}
              >
                <div className="p-4">
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className={`text-[10px] font-bold ${getTaskTypeColor(task.type)}`}>
                          {task.type.charAt(0).toUpperCase() + task.type.slice(1)}
                        </span>
                        {completedTasks.has(task.id) && (
                          <CheckCircle size={12} className="text-emerald-600" />
                        )}
                      </div>
                      <h4 className="font-bold text-text-primary text-sm">{task.title}</h4>
                      <p className="text-xs text-brand-muted line-clamp-2 mt-1">
                        {task.description || task.reason}
                      </p>
                    </div>
                    <div className="text-right">
                      <span className="text-[10px] font-mono text-brand-muted">{task.estimated_minutes} min</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 pt-3 border-t border-brand-primary/5">
                    <span className={`text-[10px] font-bold ${task.priority === "high" ? "text-brand-coral" : "text-brand-secondary"}`}>
                      {task.priority}
                    </span>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleTaskComplete(task.id, task.type);
                      }}
                      disabled={completedTasks.has(task.id)}
                    >
                      {completedTasks.has(task.id) ? "Done" : "Start"}
                    </Button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>

        {/* Continue learning / Open repairs */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Card interactive={false} className="p-6">
            <h3 className="font-bold text-text-primary text-lg mb-4">Continue Learning</h3>
            <p className="text-sm text-brand-muted mb-4">
              Pick up where you left off. Your last session is waiting.
            </p>
            <Button variant="outline" size="sm" onClick={() => { /* Continue */ }}>
              <ArrowRight size={14} className="mr-2" />
              Resume Last Activity
            </Button>
          </Card>
          <Card interactive={false} className="p-6">
            <h3 className="font-bold text-text-primary text-lg mb-4">Open Repairs</h3>
            <p className="text-sm text-brand-muted mb-4">
              Fix gaps identified in your recent practice attempts.
            </p>
            <Button variant="outline" size="sm" onClick={() => { /* Go to repairs */ }}>
              <ArrowRight size={14} className="mr-2" />
              View Repairs
            </Button>
          </Card>
        </div>
      </div>
    </div>
  );
}

function getTaskTypeColor(type?: string) {
  switch (type) {
    case "lesson": return "text-brand-primary";
    case "practice": return "text-brand-secondary";
    case "repair": return "text-brand-coral";
    case "review": return "text-brand-purple";
    case "assessment": return "text-brand-orange";
    case "project": return "text-brand-green";
    default: return "text-brand-muted";
  }
}
