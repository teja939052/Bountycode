import { motion, useReducedMotion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Lightbulb,
  Loader2,
  Trophy,
} from "lucide-react";
import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";

import Markdown from "../components/learning/Markdown";
import CodingWorkspace from "../components/practice-universal/CodingWorkspace";
import { Button } from "../design-system/Button";
import { Card } from "../design-system/Card";
import { PageShell } from "../design-system/PageShell";
import api from "../services/api";

const FoundationLabSlot = lazy(() => import("../components/learning/foundation-labs/FoundationLabSlot"));

interface QuizContent {
  question: string;
  options: string[];
}

interface SectionContent {
  heading?: string;
  body?: string;
  code?: string;
  pro_tip?: string;
}

interface MistakeContent {
  mistake?: string;
  fix?: string;
  code?: string;
  fixed_code?: string;
}

interface ExerciseContent {
  description?: string;
  starter_code?: string;
  hints?: string[];
  expected_output?: string;
}

interface LessonContent {
  theory?: string;
  analogy?: string;
  sections?: SectionContent[];
  code_example?: { code?: string; annotations?: { line: number; text: string }[] };
  common_mistakes?: MistakeContent[];
  exercise?: ExerciseContent;
  quiz?: QuizContent;
  quizzes?: QuizContent[];
  key_takeaways?: string[];
  next_steps?: string;
}

interface LessonMeta {
  id: string;
  title: string;
  type?: string;
  xp?: number;
}

interface LessonPayload {
  lesson: LessonMeta;
  completed: boolean;
  next_lesson: LessonMeta | null;
  level: { id: string; name: string; emoji?: string; color?: string };
  content: LessonContent;
  quiz_progress: { required: string[]; passed: number[] };
}

interface QuizVerdict {
  is_correct: boolean;
  explanation: string | null;
}

interface CompletionResult {
  xp_gained?: number;
  bonus_xp?: number;
  total_xp?: number;
  already_completed?: boolean;
}

/** Every quiz the lesson presents, in the same order the API grades them. */
function quizzesOf(content: LessonContent): QuizContent[] {
  const list: QuizContent[] = [];
  if (content.quiz) list.push(content.quiz);
  for (const quiz of content.quizzes || []) {
    if (!list.includes(quiz)) list.push(quiz);
  }
  return list;
}

function CodeBlock({ code }: { code?: string }) {
  if (!code) return null;
  return (
    <pre className="my-3 overflow-x-auto rounded-xl border border-border bg-[#F6F8F3] p-4 font-mono text-[13px] leading-relaxed text-[#2F3E2F]">
      <code>{code}</code>
    </pre>
  );
}


type LabKind = "prefix" | "binary" | "array";
function labFor(title: string): LabKind | null {
  if (/\bprefix sums?\b/i.test(title)) return "prefix";
  if (/\bbinary search\b/i.test(title) && !/rotated|answer|lower bound|upper bound/i.test(title)) return "binary";
  if (/\b(array indexing|array basics|array access|list indexing|indexing lists)\b/i.test(title)) return "array";
  return null;
}

function ConceptLab({kind, mode}: {kind: LabKind; mode: "watch" | "try"}) {
  const values = kind === "binary" ? [3, 7, 12, 18, 24, 31, 39, 46] : [3, 5, 2, 7, 4];
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [left, setLeft] = useState(1);
  const [right, setRight] = useState(3);
  const [target, setTarget] = useState(31);
  const [range, setRange] = useState({lo: 0, hi: 7, found: false, attempts: 0});
  const reduced = useReducedMotion();
  const prefixes = values.reduce<number[]>((a, n) => [...a, a[a.length - 1] + n], [0]);
  const trace: {lo: number; hi: number; mid: number}[] = [];
  if (kind === "binary") {
    let lo = 0, hi = values.length - 1;
    while (lo <= hi) {
      const mid = Math.floor((lo + hi) / 2);
      trace.push({lo, hi, mid});
      if (values[mid] === 31) break;
      if (values[mid] < 31) lo = mid + 1; else hi = mid - 1;
    }
  }
  const max = kind === "binary" ? trace.length - 1 : kind === "prefix" ? values.length : values.length - 1;
  useEffect(() => {
    setFrame(0);
    setPlaying(mode === "watch" && !reduced);
  }, [kind, mode, reduced]);
  useEffect(() => {
    if (!playing || mode !== "watch") return;
    if (frame >= max) { setPlaying(false); return; }
    const timer = window.setTimeout(() => setFrame(f => Math.min(max, f + 1)), 950);
    return () => window.clearTimeout(timer);
  }, [playing, frame, max, mode]);
  const active = kind === "binary" ? (mode === "watch" ? trace[frame]?.mid : -1) : kind === "prefix" ? frame - 1 : frame;
  const searchRange = mode === "watch" ? trace[frame] : range;
  function probe(i: number) {
    if (kind !== "binary" || mode !== "try" || range.found || i < range.lo || i > range.hi) return;
    setRange(old => ({lo: values[i] < target ? i + 1 : old.lo, hi: values[i] > target ? i - 1 : old.hi, found: values[i] === target, attempts: old.attempts + 1}));
  }
  const highlighted = (i: number) => kind === "binary" ? !!searchRange && i >= searchRange.lo && i <= searchRange.hi : mode === "try" ? (kind === "array" ? i === left : i >= left && i <= right) : i === active;
  return <div className="space-y-6 rounded-2xl border border-[#3e5360] bg-[#10232c] p-4 text-white sm:p-7">
    <div className="flex flex-wrap items-center justify-between gap-3"><span className="font-mono text-xs uppercase tracking-[.18em] text-[#a5dfba]">{mode === "watch" ? "Animated explanation" : "Your experiment"}</span><span className="text-xs text-[#bdd0d4]">Illustration · not graded</span></div>
    <p className="text-lg leading-relaxed">{kind === "prefix" ? (mode === "watch" ? "Watch each running total inherit the sum before it." : "Move the boundaries. The difference of two prefix totals is the selected sum.") : kind === "binary" ? (mode === "watch" ? "Find 31 by comparing the middle element and discarding the impossible half." : "Choose a target, then probe the sorted array. Try to minimize comparisons.") : "An index is a position, not the value stored at that position."}</p>
    <div className="grid gap-2" style={{gridTemplateColumns:"repeat(" + values.length + ", minmax(0, 1fr))"}}>
      {values.map((n,i)=><div key={i} className="min-w-0 text-center"><motion.button type="button" disabled={mode !== "try" || kind === "prefix" || (kind === "binary" && (range.found || i < range.lo || i > range.hi))} onClick={()=>kind==="binary"?probe(i):setLeft(i)} layout={!reduced} animate={{scale:i===active&&mode==="watch"&&!reduced?1.08:1,opacity:highlighted(i)?1:.42}} className={"w-full min-h-14 rounded-lg border font-mono text-lg font-bold sm:min-h-20 sm:text-2xl "+(highlighted(i)?"border-[#a5dfba] bg-[#285e4b]":"border-[#58707b] bg-[#203943]")}>{n}</motion.button><span className="mt-2 block font-mono text-xs text-[#bdd0d4]">{i}</span></div>)}
    </div>
    {kind==="prefix"&&<div><p className="mb-2 text-xs uppercase tracking-wider text-[#bdd0d4]">Prefix array</p><div className="grid gap-1" style={{gridTemplateColumns:"repeat("+prefixes.length+",minmax(0,1fr))"}}>{prefixes.map((v,i)=><motion.div key={i} animate={{opacity:mode==="try"||i<=frame?1:.25}} className="rounded bg-[#294b4e] py-3 text-center font-mono text-lg">{mode==="try"||i<=frame?v:"–"}</motion.div>)}</div></div>}
    {mode==="watch"?<><p aria-live="polite" className="min-h-12 text-[#d5e8d8]">{kind==="prefix"?(frame===0?"Start with P[0] = 0.":prefixes[frame-1]+" + "+values[frame-1]+" = "+prefixes[frame]):kind==="binary"?("Probe index "+active+": "+values[active]+(values[active]===31?" — found!":values[active]<31?" is too small. Discard the lower side.":" is too large. Discard the upper side.")):("Index "+frame+" stores "+values[frame]+".")}</p><div className="flex flex-wrap gap-2"><button type="button" className="rounded-lg border border-[#66818b] px-4 py-2" disabled={frame===0} onClick={()=>{setPlaying(false);setFrame(f=>Math.max(0,f-1))}}>Previous</button><button type="button" className="rounded-lg border border-[#66818b] px-4 py-2" onClick={()=>{if(frame>=max){setFrame(0);setPlaying(!reduced)}else setPlaying(p=>!p)}}>{frame>=max?"Replay":playing?"Pause":"Play"}</button><button type="button" className="rounded-lg border border-[#66818b] px-4 py-2" disabled={frame>=max} onClick={()=>{setPlaying(false);setFrame(f=>Math.min(max,f+1))}}>Next step</button></div></>:kind==="prefix"?<div className="space-y-3"><label className="block">Start: {left}<input className="block w-full accent-[#a5dfba]" type="range" min={0} max={values.length-1} value={left} onChange={e=>{const v=Number(e.target.value);setLeft(v);setRight(r=>Math.max(r,v))}}/></label><label className="block">End: {right}<input className="block w-full accent-[#a5dfba]" type="range" min={0} max={values.length-1} value={right} onChange={e=>{const v=Number(e.target.value);setRight(v);setLeft(l=>Math.min(l,v))}}/></label><p className="rounded-lg bg-[#294b4e] p-4 text-center font-mono text-xl" aria-live="polite">P[{right+1}] − P[{left}] = {prefixes[right+1]} − {prefixes[left]} = {prefixes[right+1]-prefixes[left]}</p></div>:kind==="binary"?<div className="space-y-3"><label className="flex items-center gap-3">Target<select className="rounded-lg bg-[#203943] p-2" value={target} onChange={e=>{setTarget(Number(e.target.value));setRange({lo:0,hi:values.length-1,found:false,attempts:0})}}>{values.map(v=><option key={v}>{v}</option>)}</select></label><p aria-live="polite">{range.found?"Found in "+range.attempts+" comparisons.":"Remaining candidates: "+(range.hi-range.lo+1)+" · Comparisons: "+range.attempts}</p><button className="rounded-lg border border-[#66818b] px-4 py-2" onClick={()=>setRange({lo:0,hi:values.length-1,found:false,attempts:0})}>Reset search</button></div>:<p aria-live="polite" className="font-mono text-xl">array[{left}] = {values[left]}</p>}
  </div>;
}

export default function LessonView() {
  const { languageId = "", levelId = "", lessonId = "" } = useParams<{
    languageId: string;
    levelId: string;
    lessonId: string;
  }>();

  const [stage, setStage] = useState(0);
  const [hintCount, setHintCount] = useState(0);
  const reduced = useReducedMotion();
  const [data, setData] = useState<LessonPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [choices, setChoices] = useState<Record<number, number>>({});
  const [verdicts, setVerdicts] = useState<Record<number, QuizVerdict>>({});
  const [passed, setPassed] = useState<number[]>([]);
  const [grading, setGrading] = useState<number | null>(null);

  const [completing, setCompleting] = useState(false);
  const [completion, setCompletion] = useState<CompletionResult | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const payload = (await api.get(
        `/api/v1/learning/${languageId}/${levelId}/${lessonId}`
      )) as LessonPayload;
      setData(payload);
      setStage(0);
      setHintCount(0);
      setPassed(payload.quiz_progress?.passed || []);
      setChoices({});
      setVerdicts({});
      setCompletion(null);
    } catch (err) {
      const detail = (err as { detail?: string })?.detail;
      setError(detail || "Could not load this lesson.");
    } finally {
      setLoading(false);
    }
  }, [languageId, levelId, lessonId]);

  useEffect(() => {
    void load();
  }, [load]);

  const quizzes = useMemo(() => (data ? quizzesOf(data.content) : []), [data]);
  const allQuizzesPassed = quizzes.every((_, index) => passed.includes(index));

  const submitQuiz = async (index: number) => {
    const choice = choices[index];
    if (choice === undefined) return;
    setGrading(index);
    setError("");
    try {
      // The server owns the answer key; the client only sends the choice.
      const verdict = (await api.post(
        `/api/v1/learning/${languageId}/${levelId}/${lessonId}/quiz`,
        { quiz_index: index, choice }
      )) as QuizVerdict;
      setVerdicts((prev) => ({ ...prev, [index]: verdict }));
      if (verdict.is_correct) {
        setPassed((prev) => (prev.includes(index) ? prev : [...prev, index]));
      }
    } catch (err) {
      const detail = (err as { detail?: string })?.detail;
      setError(detail || "Could not grade that answer.");
    } finally {
      setGrading(null);
    }
  };

  const completeLesson = async () => {
    setCompleting(true);
    setError("");
    try {
      const result = (await api.post(
        `/api/v1/learning/${languageId}/${levelId}/${lessonId}/complete`,
        {}
      )) as CompletionResult;
      setCompletion(result);
      setData((prev) => (prev ? { ...prev, completed: true } : prev));
    } catch (err) {
      const detail = (err as { detail?: string })?.detail;
      setError(detail || "Could not complete this lesson.");
    } finally {
      setCompleting(false);
    }
  };

  if (loading) {
    return (
      <PageShell theme="nature" className="max-w-4xl mx-auto px-4 py-10">
        <div className="flex items-center gap-3 text-text-muted">
          <Loader2 size={18} className="animate-spin" /> Loading lesson…
        </div>
      </PageShell>
    );
  }

  if (!data) {
    return (
      <PageShell theme="nature" className="max-w-4xl mx-auto px-4 py-10">
        <Card>
          <p className="mb-4 text-sm text-red-500">{error || "Lesson not found."}</p>
          <Link to={`/learn/${languageId}`}>
            <Button variant="outline" size="sm">
              <ArrowLeft size={16} className="mr-2" /> Back to path
            </Button>
          </Link>
        </Card>
      </PageShell>
    );
  }

  const { lesson, content, level, next_lesson: nextLesson } = data;
  const completed = data.completed || Boolean(completion);
  const lab = labFor(lesson.title);
  const deck: {id:string; label:string; title:string; body:ReactNode; blocked?:boolean}[] = [];
  const add = (id:string,label:string,title:string,body:ReactNode,blocked=false) => deck.push({id,label,title,body,blocked});
  if(content.analogy) add("purpose","Purpose","Why this idea matters",<blockquote className="border-l-4 border-[#78a88d] pl-5 text-xl leading-relaxed">{content.analogy}</blockquote>);
  if(content.theory) {
    const chunks = content.theory.includes("~~~") || content.theory.includes(String.fromCharCode(96,96,96)) ? [content.theory] : content.theory.split(/\n\s*\n/).filter(x=>x.trim());
    chunks.forEach((part,i)=>add("theory-"+i,"Intuition",i===0?"Understand the idea":"Build your mental model",<div className="prose max-w-none text-lg leading-relaxed"><Markdown>{part}</Markdown></div>));
  }
  (content.sections||[]).forEach((section,i)=>add("section-"+i,"Explanation",section.heading||"Understand the concept",<div className="space-y-4">{section.body&&<Markdown>{section.body}</Markdown>}<CodeBlock code={section.code}/>{section.pro_tip&&<p className="rounded-lg bg-[#e7eee1] p-4"><strong>Remember: </strong>{section.pro_tip}</p>}</div>));
  if(lab) {
    add("watch","Demonstration","Watch the idea come alive",<ConceptLab key={lesson.id+"-watch"} kind={lab} mode="watch"/>);
    add("try","Experiment","Now you control it",<ConceptLab key={lesson.id+"-try"} kind={lab} mode="try"/>);
  }
  if(languageId === "java" && lesson.id === "java-05-loops") {
    add("visual-preview","Interactive trace","See the loop boundary move",<Suspense fallback={<p role="status">Loading the loop trace…</p>}><FoundationLabSlot lessonSlug={lesson.id} preferredLanguage={languageId}/></Suspense>);
  }
  if(languageId === "java" && lesson.id === "java-06-arrays") {
    add("visual-preview","Interactive trace","Read a Java array by index",<Suspense fallback={<p role="status">Loading the array trace…</p>}><FoundationLabSlot lessonSlug={lesson.id} preferredLanguage={languageId}/></Suspense>);
  }
  if(content.code_example?.code) add("example","Implementation","Translate the idea into code",<div><CodeBlock code={content.code_example.code}/>{content.code_example.annotations?.map((note,i)=><p key={i} className="mb-2"><span className="font-mono text-xs">Line {note.line} · </span>{note.text}</p>)}</div>);
  (content.common_mistakes||[]).forEach((mistake,i)=>add("mistake-"+i,"Contrast","Recognize a common mistake",<div className="space-y-3">{mistake.mistake&&<p className="font-medium text-red-700">{mistake.mistake}</p>}<CodeBlock code={mistake.code}/>{mistake.fix&&<p>{mistake.fix}</p>}<CodeBlock code={mistake.fixed_code}/></div>));
  if(content.exercise?.description) add("practice","Practice","Try it with real code",<div className="space-y-4"><p>{content.exercise.description}</p>{content.exercise.expected_output&&<p className="font-mono text-sm">Expected output: {content.exercise.expected_output}</p>}<CodingWorkspace configuration={{draftId:`${lesson.id}:exercise`,starterCode:content.exercise.starter_code||"",language:languageId,testCases:content.exercise.expected_output?[{input:"",expected:content.exercise.expected_output}]:[],problemTitle:lesson.title,problemStatement:content.exercise.description,constraints:[],examples:[],hints:(content.exercise.hints||[]).map((text,level)=>({text,level:level+1})),difficulty:"lesson",allowVerifiedSubmit:false}} studentState={{attempts:0,hintsUsed:hintCount,timeSpentSeconds:0}} onSubmit={()=>undefined} onHint={(level)=>setHintCount(current=>Math.max(current,level))} onComplete={()=>undefined}/>{(content.exercise.hints||[]).slice(0,hintCount).map((h,i)=><p className="border-l-4 border-[#78a88d] pl-3" key={i}>{h}</p>)}{hintCount<(content.exercise.hints||[]).length&&<Button variant="outline" onClick={()=>setHintCount(c=>c+1)}><Lightbulb size={16} className="mr-2"/>Reveal next hint</Button>}</div>);
  quizzes.forEach((quiz,index)=>{
    const verdict=verdicts[index], isPassed=passed.includes(index);
    add("quiz-"+index,"Knowledge check","Apply what you understood",<div className="space-y-4"><p className="text-xl font-medium">{quiz.question}</p><div className="space-y-2">{quiz.options.map((option,i)=><button key={i} type="button" aria-pressed={choices[index]===i} disabled={grading!==null||isPassed} onClick={()=>setChoices(prev=>({...prev,[index]:i}))} className={"flex w-full items-center gap-3 rounded-xl border-2 p-4 text-left transition-colors "+(choices[index]===i?"border-[#397b56] bg-[#e7eee1]":"border-[#d5ddd1] bg-white hover:border-[#78a88d]")}><span className="grid h-8 w-8 shrink-0 place-items-center rounded bg-[#e7eee1] font-mono text-sm">{String.fromCharCode(65+i)}</span>{option}</button>)}</div>{!isPassed&&<Button disabled={choices[index]===undefined||grading!==null} onClick={()=>void submitQuiz(index)}>{grading===index?"Checking…":"Check answer"}</Button>}{isPassed&&<p role="status" className="flex gap-2 font-medium text-[#397b56]"><CheckCircle2 size={20}/> Passed</p>}{verdict&&<div role="status" className={"rounded-xl border p-4 "+(verdict.is_correct?"border-[#78a88d] bg-[#e7eee1]":"border-amber-300 bg-amber-50")}><p className="font-semibold">{verdict.is_correct?"You got it.":"Not quite yet."}</p><p className="mt-2">{verdict.is_correct?verdict.explanation||"Correct.": "Review the explanation or example, then try again."}</p>{!verdict.is_correct&&<button type="button" className="mt-3 font-medium underline" onClick={()=>setStage(0)}>Review the lesson</button>}</div>}</div>,!isPassed);
  });
  add("finish","Connect the dots","Bring it all together",<div className="space-y-5">{(content.key_takeaways||[]).map((x,i)=><p key={i} className="flex items-start gap-3"><CheckCircle2 size={20} className="mt-1 shrink-0 text-[#397b56]"/>{x}</p>)}{content.next_steps&&<p>{content.next_steps}</p>}{completed?<p role="status" className="font-semibold text-[#397b56]">Lesson completed{completion?.xp_gained?" · "+completion.xp_gained+" XP":""}.</p>:<><p className="text-sm text-[#526456]">Complete the lesson after all server-graded checks pass. This is lesson completion, not a mastery certification.</p><Button disabled={completing||!allQuizzesPassed} onClick={()=>void completeLesson()}>{completing?<Loader2 size={16} className="mr-2 animate-spin"/>:<Trophy size={16} className="mr-2"/>}Complete lesson</Button></>}{completed&&nextLesson&&<Link className="block font-medium text-[#397b56] underline" to={"/learn/"+languageId+"/"+levelId+"/"+nextLesson.id}>Next: {nextLesson.title}</Link>}</div>);
  const index=Math.min(stage,deck.length-1), current=deck[index];
  return <div className="min-h-[calc(100dvh-70px)] bg-[#f8f9f3] text-[#233b31]">
    <div className="mx-auto max-w-5xl px-4 pb-28 pt-5 sm:px-8">
      <header className="mb-9 flex items-center gap-4">
        <Link to={"/learn/"+languageId} aria-label="Return to learning path" className="grid h-11 w-11 shrink-0 place-items-center rounded-full border border-[#cbd7ca]"><ArrowLeft size={20}/></Link>
        <div className="min-w-0 flex-1"><p className="truncate text-xs font-semibold uppercase tracking-wider text-[#526456]">{level.name} / {lesson.title}</p><div className="mt-3 flex gap-1" role="progressbar" aria-valuenow={index+1} aria-valuemin={0} aria-valuemax={deck.length} aria-label="Lesson walkthrough">{deck.map((x,i)=><span key={x.id} className={"h-2 flex-1 rounded-full "+(i<=index?"bg-[#397b56]":"bg-[#dce5d9]")}/>)}</div></div>
        <span className="shrink-0 font-mono text-sm">{index+1}/{deck.length}</span>
      </header>
      {error&&<p role="alert" className="mb-4 rounded-lg border border-red-300 bg-red-50 p-4 text-red-700">{error}</p>}
      <motion.main key={lesson.id+"-"+current.id} initial={reduced?false:{opacity:0,y:12}} animate={{opacity:1,y:0}} transition={{duration:reduced?0:.24}} className="mx-auto max-w-3xl">
        <div className="mb-6 flex items-start gap-4"><svg aria-hidden="true" viewBox="0 0 48 48" className="h-14 w-14 shrink-0"><path d="M21 2H27V10H21Z" fill="#d6ad61"/><path d="M10 10H38V16H44V36H38V42H10V36H4V16H10Z" fill="#437d68"/><rect x="10" y="18" width="28" height="16" fill="#203c37"/><rect x="14" y="22" width="6" height="6" fill="#d5f6bd"/><rect x="28" y="22" width="6" height="6" fill="#d5f6bd"/><rect x="19" y="37" width="10" height="3" fill="#e7bf76"/></svg><div><p className="mb-2 font-mono text-xs font-semibold uppercase tracking-[.16em] text-[#397b56]">Captain Byte · {current.label}</p><h1 className="text-2xl font-bold leading-tight sm:text-4xl">{current.title}</h1></div></div>
        <div className="space-y-4 text-base leading-relaxed sm:text-lg">{current.body}</div>
      </motion.main>
      <footer className="fixed inset-x-0 bottom-0 z-30 border-t border-[#d5ddd1] bg-[#f8f9f3] px-4 py-4"><div className="mx-auto flex max-w-3xl items-center justify-between gap-4"><button type="button" disabled={index===0||grading!==null||completing} onClick={()=>setStage(i=>Math.max(0,i-1))} className="rounded-xl border border-[#cbd7ca] px-5 py-3 font-medium disabled:opacity-40">Back</button><span className="hidden text-xs text-[#526456] sm:inline">{current.blocked?"Pass this check to continue":current.label}</span>{index<deck.length-1?<button type="button" disabled={current.blocked||grading!==null||completing} onClick={()=>setStage(i=>Math.min(deck.length-1,i+1))} className="flex items-center gap-2 rounded-xl bg-[#285e43] px-6 py-3 font-semibold text-white disabled:opacity-40">{current.id==="watch"?"Let me try":current.id==="try"?"Continue learning":"Continue"}<ArrowRight size={18}/></button>:<Link to={"/learn/"+languageId} className="rounded-xl bg-[#285e43] px-6 py-3 font-semibold text-white">Return to path</Link>}</div></footer>
    </div>
  </div>;
}
