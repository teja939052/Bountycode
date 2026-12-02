import { useCallback, useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, RotateCcw, Copy, Bot, Sparkles, ArrowUp, ArrowDown } from "lucide-react";
import api from "@/services/api";
import { Mentor } from "@/design-system/Mentor";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";

type MessageRole = "user" | "captain";

interface CaptainMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: number;
  mood?: "welcome" | "briefing" | "proud" | "encouraging" | "serious" | "celebrating";
}

type CaptainBytePanelProps = {
  activityContext?: {
    activity_type?: string;
    skill_id?: string;
    topic?: string;
    language?: string;
    code?: string;
    output?: string;
    expected_output?: string;
    error_message?: string;
    test_results?: any[];
    lesson_id?: string;
    question_id?: string;
    metadata?: Record<string, unknown>;
  };
  compact?: boolean;
  className?: string;
};

export default function CaptainBytePanel({
  activityContext,
  compact = false,
  className = "",
}: CaptainBytePanelProps) {
  const reduced = useReducedMotion();
  const [messages, setMessages] = useState<CaptainMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [hintsUsed, setHintsUsed] = useState(0);
  const [attemptNumber, setAttemptNumber] = useState(1);
  const [timeStarted, setTimeStarted] = useState<number | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (messages.length === 0) {
      const welcome: CaptainMessage = {
        id: "welcome",
        role: "captain",
        content: "Hello! I'm Captain Byte. I can help you understand concepts, debug code, work through problems step by step, or explain anything you're stuck on. What would you like to work on?",
        timestamp: Date.now(),
        mood: "welcome",
      };
      setMessages([welcome]);
      setTimeStarted(Date.now());
    }
  }, [messages]);

  const sendMessage = useCallback(async () => {
    if (!input.trim() || loading) return;

    const userMessage: CaptainMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: input,
      timestamp: Date.now(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const timeSpent = timeStarted ? Math.floor((Date.now() - timeStarted) / 1000) : 0;
      const data = await api.captainByte.respond({
        activity_type: activityContext?.activity_type || "practice",
        skill_id: activityContext?.skill_id || "general",
        language: activityContext?.language,
        code: activityContext?.code,
        output: activityContext?.output,
        expected_output: activityContext?.expected_output,
        error_message: activityContext?.error_message,
        test_results: activityContext?.test_results,
        hints_used: hintsUsed + 1,
        attempt_number: attemptNumber,
        time_spent_seconds: timeSpent,
        question_id: activityContext?.question_id,
        student_message: input,
        metadata: {
          ...activityContext?.metadata,
          conversation_turn: messages.length + 1,
        },
      });

      const captainMessage: CaptainMessage = {
        id: `captain-${Date.now()}`,
        role: "captain",
        content: data.message || "I'm having trouble responding right now. Try again in a moment.",
        timestamp: Date.now(),
        mood: data.mood || "encouraging",
      };

      setMessages((prev) => [...prev, captainMessage]);
      setHintsUsed((prev) => prev + 1);
      setAttemptNumber((prev) => prev + 1);
    } catch (err: any) {
      const errorMessage: CaptainMessage = {
        id: `captain-error-${Date.now()}`,
        role: "captain",
        content: "Captain Byte is taking a break. Try running your code first, then ask for help.",
        timestamp: Date.now(),
        mood: "serious",
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  }, [
    input,
    loading,
    activityContext,
    hintsUsed,
    attemptNumber,
    timeStarted,
    messages.length,
  ]);

  const clearConversation = () => {
    setMessages([]);
    setHintsUsed(0);
    setAttemptNumber(1);
    setTimeStarted(null);
  };

  const moodIcons: Record<string, string> = {
    welcome: "\uD83D\uDC4B",
    briefing: "\uD83D\uDCBB",
    proud: "\uD83D\uDC51",
    encouraging: "\uD83D\uDCAA",
    serious: "\uD83D\uDDFF",
    celebrating: "\uD83C\uDF89",
  };

  return (
    <motion.div
      initial={reduced ? {} : { opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`flex flex-col gap-3 ${className}`}
    >
      <div className="flex items-center justify-between gap-3 border-b border-brand-primary/10 bg-gradient-to-r from-white to-brand-gold-pale px-3 py-2">
        <div className="flex items-center gap-2">
          <div className="w-6 h-6 rounded-full bg-brand-secondary flex items-center justify-center text-[10px]">
            <Bot size={12} />
          </div>
          <div className="min-w-0">
            <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">Captain Byte</div>
            <div className="text-sm font-semibold text-text-primary">Contextual Tutor</div>
          </div>
        </div>
        <button
          onClick={clearConversation}
          className="rounded-full p-1.5 text-xs text-brand-muted hover:text-text-primary transition-colors"
          title="Clear conversation"
        >
          <RotateCcw size={12} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3 bg-brand-bg/30 rounded-xl border border-brand-primary/5">
        <AnimatePresence>
          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className={`flex gap-3 max-w-[90%] ${msg.role === "user" ? "flex-row-reverse" : "flex-row"}`}
            >
              {msg.role === "captain" ? (
                <>
                  <div className="w-6 h-6 rounded-full bg-brand-secondary flex shrink-0 items-center justify-center text-[10px]">
                    {moodIcons[msg.mood || "encouraging"]}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="bounty-card p-3 text-sm text-text leading-relaxed">
                      {msg.content}
                    </div>
                    <div className="text-[10px] text-brand-muted mt-1">
                      Captain Byte · {new Date(msg.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                    </div>
                  </div>
                </>
              ) : (
                <div className="flex-1 min-w-0">
                  <div className="bounty-card p-3 text-sm text-text-primary bg-brand-primary/10 border border-brand-primary/20">
                    {msg.content}
                  </div>
                  <div className="text-[10px] text-brand-muted mt-1 text-right">
                    You · {new Date(msg.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  </div>
                </div>
              )}
            </motion.div>
          ))}
          <div ref={messagesEndRef} />
        </AnimatePresence>
      </div>

      <div className="border-t border-brand-primary/10 bg-white px-3 py-2">
        <div className="relative">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
              }
            }}
            placeholder={compact ? "Ask Captain Byte..." : "Ask Captain Byte a question or request help..."}
            className={`w-full p-2 text-sm rounded-xl border border-brand-primary/15 bg-brand-bg focus:outline-none focus:border-brand-primary resize-none ${
              compact ? "h-8 text-[11px] p-1.5" : "h-12"
            }`}
            rows={compact ? 1 : 2}
            maxRows={compact ? 1 : 4}
          />
          <button
            onClick={sendMessage}
            disabled={loading || !input.trim()}
            className="absolute right-1 top-1 p-1.5 text-xs bg-brand-primary text-white rounded-full hover:opacity-90 disabled:opacity-50 transition-colors"
          >
            <Send size={12} />
          </button>
        </div>
        {!compact && (
          <div className="flex items-center justify-between mt-1 px-1 text-[10px] text-brand-muted">
            <span>Hints used: {hintsUsed}</span>
            <span>Attempt: {attemptNumber}</span>
            <span>{timeStarted ? `Time: ${Math.floor((Date.now() - timeStarted) / 1000)}s` : "Time: 0s"}</span>
          </div>
        )}
      </div>
    </motion.div>
  );
}
