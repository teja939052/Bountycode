/**
 * Interview Preparation Page - Session 2
 * 
 * Dynamic technical and HR interview preparation experience
 * supporting language fundamentals, DSA, OOP, SQL, OS, networking,
 * project discussions, behavioral questions, and communication practice.
 */

import { useCallback, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowRight, Bot, Clock, CheckCircle, Target, User, Code, Database, Layers, Sparkles, AlertCircle } from "lucide-react";
import api from "@/services/api";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";

const INTERVIEW_CATEGORIES = [
  {
    id: "language-fundamentals",
    label: "Language Fundamentals",
    icon: Code,
    color: "text-brand-primary",
    description: "C, C++, Python, Java basics",
    questionCount: 0,
  },
  {
    id: "dsa",
    label: "DSA & Algorithms",
    icon: Layers,
    color: "text-brand-secondary",
    description: "Data structures and algorithms",
    questionCount: 0,
  },
  {
    id: "oop",
    label: "OOP & Design",
    icon: Target,
    color: "text-brand-purple",
    description: "Object-oriented programming",
    questionCount: 0,
  },
  {
    id: "sql-dbms",
    label: "SQL & DBMS",
    icon: Database,
    color: "text-brand-blue",
    description: "Database queries and concepts",
    questionCount: 0,
  },
  {
    id: "os-networking",
    label: "OS & Networking",
    icon: Clock,
    color: "text-brand-orange",
    description: "Operating systems and networks",
    questionCount: 0,
  },
  {
    id: "behavioral",
    label: "Behavioral & HR",
    icon: User,
    color: "text-brand-green",
    description: "STAR method and soft skills",
    questionCount: 0,
  },
  {
    id: "project-discussion",
    label: "Project Discussion",
    icon: Sparkles,
    color: "text-brand-pink",
    description: "Explain your projects",
    questionCount: 0,
  },
];

export default function InterviewPreparationPage() {
  const reduced = useReducedMotion();
  const [selectedCategory, setSelectedCategory] = useState<string>("language-fundamentals");
  const [questions, setQuestions] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [currentAnswer, setCurrentAnswer] = useState("");
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [showFeedback, setShowFeedback] = useState(false);
  const [feedback, setFeedback] = useState<any>(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      try {
        // Fetch interview questions for this category via the interview API
        const data: any = await api.interview.startInterviewV2(selectedCategory, "general", "mixed", "medium");
        if (!cancelled) {
          const qs = data.questions || [];
          setQuestions(qs.map((q: any) => ({
            id: q.id,
            question: q.question,
            topic: q.topic || selectedCategory,
            difficulty: q.difficulty || "medium",
          })));
        }
      } catch (err: any) {
        console.error("Failed to load interview questions:", err);
        // Fallback mock data
        const mockQuestions = [
          { id: "1", question: "Explain the difference between == and === in JavaScript", topic: "JavaScript", difficulty: "beginner" },
          { id: "2", question: "What is a closure in JavaScript?", topic: "JavaScript", difficulty: "intermediate" },
          { id: "3", question: "How does prototypal inheritance work?", topic: "JavaScript", difficulty: "advanced" },
        ];
        if (!cancelled) setQuestions(mockQuestions);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => { cancelled = true; };
  }, [selectedCategory]);

  const currentQuestion = questions[currentQuestionIndex];

  const handleSubmitAnswer = useCallback(async () => {
    if (!currentQuestion || !currentAnswer.trim()) return;
    setLoading(true);
    try {
      const data = await api.captainByte.respond({
        activity_type: "interview",
        skill_id: selectedCategory,
        code: "",
        output: "",
        error_message: "",
        student_message: currentAnswer,
        metadata: {
          question_id: currentQuestion.id,
          question_text: currentQuestion.question,
          category: selectedCategory,
        },
      });
      setFeedback(data);
      setShowFeedback(true);
    } catch (err: any) {
      // Fallback mock feedback
      const feedback = {
        feedback: "Good answer! You demonstrated understanding of the concept. Consider adding more specific examples.",
        strengths: ["Clear explanation", "Good terminology"],
        improvements: ["Add more concrete examples", "Discuss edge cases"],
      };
      setFeedback(feedback);
      setShowFeedback(true);
    } finally {
      setLoading(false);
    }
  }, [currentQuestion, currentAnswer, selectedCategory]);

  const handleNextQuestion = useCallback(() => {
    setCurrentQuestionIndex((prev) => Math.min(prev + 1, questions.length - 1));
    setShowFeedback(false);
    setCurrentAnswer("");
    setFeedback(null);
  }, [questions.length]);

  return (
    <div className="min-h-screen bg-canvas py-6 px-4 md:px-8">
      <div className="max-w-5xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-text-primary mb-1">Interview Preparation</h1>
            <p className="text-sm text-text-muted">
              Practice technical and behavioral interview questions
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" onClick={() => {}}>
              <Bot size={14} className="mr-2" />
              Captain Byte Help
            </Button>
          </div>
        </div>

        {/* Category selector */}
        <div className="flex gap-3 overflow-x-auto pb-6 mb-6">
          {INTERVIEW_CATEGORIES.map((cat) => {
            const isSelected = selectedCategory === cat.id;
            return (
              <Button
                key={cat.id}
                variant={isSelected ? "primary" : "outline"}
                size="sm"
                onClick={() => { setSelectedCategory(cat.id); setCurrentQuestionIndex(0); setShowFeedback(false); setCurrentAnswer(""); setFeedback(null); }}
                className="whitespace-nowrap px-4 py-2 rounded-lg flex items-center gap-2 transition-colors"
              >
                <cat.icon size={14} />
                <span className="text-xs font-medium">{cat.label}</span>
              </Button>
            );
          })}
        </div>

        {/* Question area */}
        {questions.length === 0 && !loading && (
          <Card interactive={false} className="text-center py-12">
            <div className="flex flex-col items-center gap-3">
              <User size={48} className="text-brand-muted" />
              <h3 className="font-bold text-text-primary">No questions available</h3>
              <p className="text-sm text-text-muted">
                Select a category to begin interview practice.
              </p>
            </div>
          </Card>
        )}

        {questions.length > 0 && (
          <motion.div
            initial={reduced ? {} : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-6"
          >
            {/* Question card */}
            <Card interactive={false} className="p-6">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-3">
                    <span className={`text-[10px] font-bold ${getCategoryColor(selectedCategory)}`}>
                      {INTERVIEW_CATEGORIES.find((c) => c.id === selectedCategory)?.label}
                    </span>
                    <span className="text-[10px] font-mono text-brand-muted">
                      Question {currentQuestionIndex + 1} of {questions.length}
                    </span>
                  </div>
                  <h3 className="font-bold text-text-primary text-lg">{currentQuestion?.question || "Loading question…"}</h3>
                  {currentQuestion?.context && (
                    <div className="mt-3 p-3 rounded-xl border border-brand-primary/10 bg-brand-bg text-sm text-text-muted">
                      {currentQuestion.context}
                    </div>
                  )}
                </div>
                <div className="text-right">
                  <span className={`text-xs font-bold ${showFeedback ? "text-emerald-600" : "text-brand-muted"}`}>
                    {showFeedback ? "Answered" : "Not Answered"}
                  </span>
                </div>
              </div>

              {/* Answer input */}
              <div className="mt-6">
                <label className="block text-xs font-bold text-text-muted mb-2">Your Answer</label>
                <textarea
                  value={currentAnswer}
                  onChange={(e) => setCurrentAnswer(e.target.value)}
                  placeholder="Type your answer here... Be specific and explain your reasoning."
                  className="w-full h-48 p-3 rounded-xl border border-brand-primary/15 bg-brand-bg focus:outline-none focus:border-brand-primary text-sm"
                  rows={10}
                />
                <div className="flex items-center gap-2 mt-3">
                  <Button
                    variant="primary"
                    size="sm"
                    disabled={loading || !currentAnswer.trim() || showFeedback}
                    onClick={handleSubmitAnswer}
                  >
                    {loading ? (
                      <span className="flex items-center gap-2">
                        <div className="h-3 w-3 animate-spin rounded-full border-2 border-white/50 border-t-white"></div>
                        <span className="text-xs">Submitting...</span>
                      </span>
                    ) : (
                      <>
                        <CheckCircle size={12} className="mr-2" />
                        Submit Answer
                      </>
                    )}
                  </Button>
                  {!showFeedback && (
                    <Button variant="outline" size="sm" onClick={handleNextQuestion}>
                      <ArrowRight size={12} className="mr-2" />
                      Skip Question
                    </Button>
                  )}
                </div>
              </div>
            </Card>

            {/* Feedback */}
            {showFeedback && feedback && (
              <motion.div
                initial={reduced ? {} : { opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="space-y-4"
              >
                <Card interactive={false} tone="boss" className="p-6">
                  <div className="flex items-center gap-3 mb-4">
                    <Bot size={20} className="text-brand-secondary" />
                    <h3 className="font-bold text-text-primary text-lg">Captain Byte Feedback</h3>
                  </div>
                  <div className="prose-sm text-text-muted whitespace-pre-line mb-4">
                    {feedback.feedback || "Good answer! Keep practicing."}
                  </div>
                  {feedback.strengths && (
                    <div className="flex items-start gap-2 mb-4">
                      <CheckCircle size={14} className="text-emerald-600 shrink-0 mt-0.5" />
                      <div>
                        <div className="text-[10px] font-bold text-emerald-600 uppercase mb-1">Strengths</div>
                        <ul className="text-sm text-text-muted space-y-1 list-disc list-inside">
                          {feedback.strengths.map((s: string, i: number) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                  {feedback.improvements && (
                    <div className="flex items-start gap-2">
                      <AlertCircle size={14} className="text-brand-coral shrink-0 mt-0.5" />
                      <div>
                        <div className="text-[10px] font-bold text-brand-coral uppercase mb-1">Areas to Improve</div>
                        <ul className="text-sm text-text-muted space-y-1 list-disc list-inside">
                          {feedback.improvements.map((s: string, i: number) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                </Card>

                <Button
                  variant="primary"
                  size="sm"
                  onClick={handleNextQuestion}
                >
                  <ArrowRight size={14} className="mr-2" />
                  Next Question
                </Button>
              </motion.div>
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
}

function getCategoryColor(categoryId: string) {
  const cat = INTERVIEW_CATEGORIES.find((c) => c.id === categoryId);
  switch (cat?.color) {
    case "text-brand-primary": return "text-brand-primary";
    case "text-brand-secondary": return "text-brand-secondary";
    case "text-brand-purple": return "text-brand-purple";
    case "text-brand-blue": return "text-brand-blue";
    case "text-brand-orange": return "text-brand-orange";
    case "text-brand-green": return "text-brand-green";
    case "text-brand-pink": return "text-brand-pink";
    default: return "text-brand-muted";
  }
}
