import { useState, useEffect } from "react";
import SectionPage from "../components/SectionPage";
import { useSearchParams, useNavigate, Link } from "react-router-dom";
import {
  Code2, Database, Calculator, Brain, BookOpen, Server,
  Mic, Network, Bug, Globe, Activity, Flame,
} from "lucide-react";

const LANGUAGE_LABELS: Record<string, string> = {
  c: "C",
  cpp: "C++",
  python: "Python",
  java: "Java",
};

const LANGUAGE_COLORS: Record<string, string> = {
  c: "text-blue-600",
  cpp: "text-purple-600",
  python: "text-yellow-600",
  java: "text-orange-600",
};

// V3 §6 — Practice is unordered & always accessible. Same patterns the
// Journey orders; student picks any. All links reuse existing engines.
export default function Practice() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const lang = searchParams.get("lang");

  // When a language is selected, show language-specific practice options
  if (lang && ["c", "cpp", "python", "java"].includes(lang)) {
    return (
      <SectionPage
        title={`${LANGUAGE_LABELS[lang]} Practice`}
        subtitle={`Practice ${LANGUAGE_LABELS[lang]} concepts, debug code, and assess your mastery.`}
        icon={Code2}
        groups={[
          {
            label: "Assessment & Diagnostic",
            items: [
              {
                to: `/ct-diagnostic?skill=${lang}.variables`,
                label: "Foundations Diagnostic",
                desc: `Assess your ${LANGUAGE_LABELS[lang]} foundations knowledge`,
                icon: Activity,
              },
              {
                to: `/question-bank?lang=${lang}`,
                label: `${LANGUAGE_LABELS[lang]} Question Bank`,
                desc: "Curated questions with verified answers",
                icon: Code2,
              },
            ],
          },
          {
            label: "Guided Practice",
            items: [
              {
                to: `/compiler?lang=${lang}`,
                label: `${LANGUAGE_LABELS[lang]} Playground`,
                desc: "Run and experiment with code freely",
                icon: Code2,
              },
              {
                to: `/compiler?lang=${lang}&mode=debug`,
                label: `${LANGUAGE_LABELS[lang]} Debugging`,
                desc: "Find and fix bugs in code snippets",
                icon: Bug,
              },
            ],
          },
          {
            label: "Back",
            items: [
              {
                to: "/practice",
                label: "All Practice Categories",
                desc: "Return to full practice catalog",
                icon: Globe,
              },
            ],
          },
        ]}
      />
    );
  }

  return (
    <SectionPage
      title="Practice by category"
      subtitle="Unordered. Pick any pattern — the Journey orders this for you when you're ready."
      icon={Code2}
      groups={[
        {
          label: "💻 Coding (40 patterns)",
          items: [
            { to: "/problems?topic=two-pointers", label: "Two Pointers", desc: "Paired scan from both ends", icon: Code2 },
            { to: "/problems?topic=sliding-window", label: "Sliding Window", desc: "Variable window over arrays/strings", icon: Code2 },
            { to: "/problems?topic=hashing", label: "Hash Lookup", desc: "O(1) membership & frequency", icon: Code2 },
            { to: "/problems?topic=binary-search", label: "Binary Search", desc: "Sorted-array divide & conquer", icon: Code2 },
            { to: "/question-bank", label: "All coding problems", desc: "100+ curated, TRUSTED only", icon: Code2 },
          ],
        },
        {
          label: "🐍 Programming Languages",
          items: [
            { to: "/ct-diagnostic?skill=computational_thinking.understanding_problems", label: "CT Diagnostic", desc: "Assess computational thinking foundations", icon: Activity },
            {
              to: "/practice?lang=c",
              label: "C Practice",
              desc: "Pointers, memory, arrays, strings",
              icon: Code2,
              color: LANGUAGE_COLORS.c,
            },
            {
              to: "/practice?lang=cpp",
              label: "C++ Practice",
              desc: "Classes, templates, STL, smart pointers",
              icon: Code2,
              color: LANGUAGE_COLORS.cpp,
            },
            {
              to: "/practice?lang=python",
              label: "Python Practice",
              desc: "Mutability, decorators, generators",
              icon: Code2,
              color: LANGUAGE_COLORS.python,
            },
            {
              to: "/practice?lang=java",
              label: "Java Practice",
              desc: "OOP, collections, exceptions, generics",
              icon: Code2,
              color: LANGUAGE_COLORS.java,
            },
          ],
        },
        {
          label: "📊 Aptitude (20 patterns)",
          items: [
            { to: "/aptitude?topic=percentages", label: "Percentages", desc: "Successive change, ratios", icon: Calculator },
            { to: "/aptitude?topic=profit-loss", label: "Profit / Loss", desc: "Transformation drills", icon: Calculator },
            { to: "/aptitude", label: "All aptitude", desc: "Timed aptitude tests", icon: Calculator },
          ],
        },
        {
          label: "🧠 Reasoning (20 patterns)",
          items: [
            { to: "/aptitude?topic=reasoning", label: "Syllogism · Blood Relations", desc: "Set logic & relation graphs", icon: Brain },
            { to: "/aptitude?topic=coding-decoding", label: "Coding-Decoding", desc: "Transformation rules", icon: Brain },
          ],
        },
        {
          label: "📚 Verbal (15 patterns)",
          items: [
            { to: "/aptitude?topic=verbal", label: "Grammar · RC · Para Jumbles", desc: "Agreement, main idea, order", icon: BookOpen },
          ],
        },
        {
          label: "🗄 SQL (10 patterns)",
          items: [
            { to: "/problems?topic=sql", label: "SELECT → JOINs → GROUP BY", desc: "Subqueries, indexes", icon: Database },
          ],
        },
        {
          label: "🖥 CS Fundamentals (15 patterns)",
          items: [
            { to: "/concepts?topic=os", label: "OS · DBMS · Networks · OOP", desc: "Processes, normalization, OSI", icon: Server },
          ],
        },
        {
          label: "🎤 Interview (10 patterns)",
          items: [
            { to: "/interview", label: "AI Interview", desc: "Technical · Behavioral · HR", icon: Mic },
            { to: "/system-design", label: "System Design", desc: "Architecture & trade-offs", icon: Network },
          ],
        },
        {
          label: "🐞 Debugging",
          items: [
            { to: "/compiler", label: "Compiler / Playground", desc: "Run & break code freely", icon: Bug },
            { to: "/compiler?mode=debug", label: "Debugging exercises", desc: "Find and fix bugs in code snippets", icon: Bug },
          ],
        },
      ]}
    />
  );
}
