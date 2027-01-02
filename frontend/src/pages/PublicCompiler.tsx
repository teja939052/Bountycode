import { lazy, Suspense, useEffect, useRef, useState, type ComponentType } from "react";
import "./publicCompilerStudio.css";
import { Link, Navigate, useLocation, useMatch } from "react-router-dom";
import { Play, Square, RotateCcw, Terminal } from "lucide-react";
import { gsap } from "gsap";
import { usePythonWarmup } from "../hooks/usePythonWarmup";
import {
  browserCompilerEnabled,
  canBackgroundCompile,
  isStandaloneProgram,
  prepareBrowserRuntime,
  precompileBrowserCode,
  runBrowserCode,
  type RuntimeMetrics,
  type RuntimePhase,
  type RuntimeProfile,
  type RuntimeProgress,
} from "../services/browserCompiler";
import { compilerApi } from "../services/api/coding";
import useAuthStore from "../store/authStore";
import type { CompilerRuntimeTrace } from "../services/compilerVisualization";
import { traceForActiveDraft,capturePracticeRun,compareCapturedRuns,type CapturedPracticeRun } from "../utils/runtimeEvidence.mjs";

// Keep the landing compiler small; load replay only for an explicit student trace.
const RuntimeTheatre = lazy(() => import("../components/bountyforge/RuntimeTheatre"));

type LanguageId = "c" | "cpp" | "python" | "java";
type EditorProps = { language: string; theme: string; value: string; onChange: (value: string) => void };
type Example = {
  title: string;
  description: string;
  code: string;
  stdin: string;
};
const CANONICAL_ORIGIN =
  import.meta.env.VITE_PUBLIC_CANONICAL_ORIGIN ||
  "https://bountycode.pages.dev";

const LANGUAGE_META: Record<
  LanguageId,
  {
    name: string;
    accent: string;
    filename: string;
    starter: string;
    examples: Example[];
  }
> = {
  c: {
    name: "C",
    accent: "#1f7a5c",
    filename: "main.c",
    starter: `#include <stdio.h>\n\nint main(void) {\n    int number;\n    scanf("%d", &number);\n    printf("%d\\n", number + 1);\n    return 0;\n}\n`,
    examples: [
      {
        title: "Read and calculate",
        description: "Read a number and print its successor.",
        code: `#include <stdio.h>\nint main(void) { int n; scanf("%d", &n); printf("%d\\n", n + 1); }`,
        stdin: "41\n",
      },
    ],
  },
  cpp: {
    name: "C++",
    accent: "#256b62",
    filename: "main.cpp",
    starter: `#include <iostream>\n#include <vector>\n#include <algorithm>\n\nint main() {\n    std::vector<int> values = {4, 1, 3, 2};\n    std::sort(values.begin(), values.end());\n    for (int value : values) std::cout << value << ' ';\n    std::cout << '\\n';\n}\n`,
    examples: [
      {
        title: "Sort a vector",
        description: "Use the standard library to order values.",
        code: `#include <iostream>\n#include <vector>\n#include <algorithm>\nint main() { std::vector<int> v{4,1,3,2}; std::sort(v.begin(), v.end()); for (int x : v) std::cout << x << ' '; }`,
        stdin: "",
      },
    ],
  },
  python: {
    name: "Python",
    accent: "#b57b2d",
    filename: "main.py",
    starter: `numbers = [4, 1, 3, 2]\nprint(sorted(numbers))\n`,
    examples: [
      {
        title: "Transform input",
        description: "Read a line and print it in uppercase.",
        code: `text = input().strip()\nprint(text.upper())`,
        stdin: "bountycode\n",
      },
    ],
  },
  java: {
    name: "Java",
    accent: "#a05c30",
    filename: "Main.java",
    starter: `import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner scanner = new Scanner(System.in);\n        int number = scanner.nextInt();\n        System.out.println(number + 1);\n    }\n}\n`,
    examples: [
      {
        title: "Java standard input",
        description: "Use Scanner to read and calculate.",
        code: `import java.util.Scanner;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner scanner = new Scanner(System.in);\n        System.out.println(scanner.nextInt() + 1);\n    }\n}`,
        stdin: "41\n",
      },
    ],
  },
};

const languageIds = Object.keys(LANGUAGE_META) as LanguageId[];
const isLanguage = (value: string | undefined): value is LanguageId =>
  Boolean(value && languageIds.includes(value as LanguageId));

function setMeta(name: string, content: string) {
  let node = document.head.querySelector(
    `meta[name="${name}"]`,
  ) as HTMLMetaElement | null;
  if (!node) {
    node = document.createElement("meta");
    node.name = name;
    document.head.appendChild(node);
  }
  node.content = content;
}
function setProperty(property: string, content: string) {
  let node = document.head.querySelector(
    `meta[property="${property}"]`,
  ) as HTMLMetaElement | null;
  if (!node) {
    node = document.createElement("meta");
    node.setAttribute("property", property);
    document.head.appendChild(node);
  }
  node.content = content;
}
function setCanonical(href: string) {
  let node = document.head.querySelector(
    "link[rel=canonical]",
  ) as HTMLLinkElement | null;
  if (!node) {
    node = document.createElement("link");
    node.rel = "canonical";
    document.head.appendChild(node);
  }
  node.href = href;
}
function readDraft(key: string, fallback: string) {
  try {
    const value = localStorage.getItem(key);
    return value === null ? fallback : value;
  } catch {
    return fallback;
  }
}
function writeDraft(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* private browsing and full storage are valid guest states */
  }
}
function removeDraft(key: string) {
  try {
    localStorage.removeItem(key);
  } catch {
    /* best effort */
  }
}
function readTabs(key: string): string[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(key) || '["main"]');
    if (Array.isArray(value)) {
      const ids = value.filter((id): id is string => typeof id === "string" && /^(main|scratch-[a-z0-9-]+)$/.test(id));
      if (ids.includes("main")) return [...new Set(ids)].slice(0, 10);
    }
  } catch { /* storage is optional */ }
  return ["main"];
}
function readProgram(key: string, fallback: {code: string; stdin: string}) {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(key) || "null");
    if (value && typeof value === "object" && "code" in value && "stdin" in value &&
        typeof value.code === "string" && typeof value.stdin === "string")
      return {code: value.code, stdin: value.stdin};
  } catch { /* Missing, malformed or unavailable storage uses the starter. */ }
  return fallback;
}
export default function PublicCompiler() {
  const rawLanguage = useMatch("/compiler/:language/*")?.params.language;
  const userId = useAuthStore(state => state.user?.id);
  const loadingIdentity = useAuthStore(state => state.loading && !state.user);
  const draftOwner = userId ? `user:${encodeURIComponent(userId)}` : "guest";
  if (rawLanguage && !isLanguage(rawLanguage))
    return <Navigate to="/compiler" replace />;
  if (loadingIdentity) return <main className="bf-main"><p role="status">Opening your compiler workspace…</p></main>;
  return (
    <CompilerWorkspace
      key={`${draftOwner}:${rawLanguage || "default"}`}
      rawLanguage={rawLanguage}
      draftOwner={draftOwner}
    />
  );
}

function CapturedRunComparisonPanel({current,reference,setReference,canPin}:{current:CapturedPracticeRun|null;reference:CapturedPracticeRun|null;setReference:(r:CapturedPracticeRun|null)=>void;canPin:boolean}){
  const comparison=compareCapturedRuns(reference,current);
  const show=(value:string|null)=>value===null?"end of stream":JSON.stringify(value);
  if(!current&&!reference)return null;
  return <section className="mt-4 rounded-2xl border border-[#dbe9df] bg-white p-4 text-[#17211b]" aria-label="Compare captured practice runs">
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div><h2 className="text-sm font-bold">Compare captured runs</h2><p className="mt-1 text-xs text-[#526158]">Pin an actual run, edit the code, and run again with the exact same input. This compares captured text and status, not a grade or an inferred execution path.</p></div>
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={!current||!canPin} onClick={()=>current&&setReference(current)} className="rounded-lg border border-[#b9d9c3] px-3 py-2 text-xs font-bold text-[#1f7a5c] disabled:opacity-50">{reference?"Replace pinned run":"Pin run as reference"}</button>
        {reference&&<button type="button" onClick={()=>setReference(null)} className="rounded-lg border border-[#dbe9df] px-3 py-2 text-xs">Clear pinned run</button>}
      </div>
    </div>
    {reference&&<div className="mt-3 space-y-3">
      <details className="rounded-lg border border-[#dbe9df] bg-[#fbfdfb] p-2 text-xs"><summary className="cursor-pointer font-bold">Inspect pinned source and input</summary><pre aria-label="Pinned run source" className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap break-words font-mono">{reference.code}</pre><pre aria-label="Pinned run input" className="mt-2 max-h-24 overflow-auto whitespace-pre-wrap break-words font-mono">{reference.stdin||"(empty input)"}</pre></details>
      {!canPin||!current?<p role="status" className="text-xs text-[#526158]">Run the current source to compare complete captured results.</p>:
      <div role="status" className="rounded-lg border border-[#dbe9df] bg-[#fbfdfb] p-3 text-xs">
        {comparison.kind==="different-input"?<p>Input differs from the pinned run. Use the exact same input to compare.</p>:
         comparison.kind==="match"?<p>Captured stdout, stderr, compiler diagnostic and exit status match. This does not establish correctness.</p>:
         comparison.kind==="stream-difference"?<><p className="font-bold text-[#8a5a22]">First captured {comparison.stream} difference · line {comparison.line}, column {comparison.column}</p><p className="mt-1 text-[#526158]">Unicode code-point coordinate within the stream, not a source line. Streams are compared in display order, not event chronology.</p><div className="mt-2 grid gap-2 sm:grid-cols-2"><div><p className="text-[#526158]">Pinned</p><pre className="font-mono">{show(comparison.reference)}</pre></div><div><p className="text-[#526158]">Latest</p><pre className="font-mono">{show(comparison.current)}</pre></div></div></>:
         comparison.kind==="status-difference"?<><p className="font-bold text-[#8a5a22]">Captured exit status differs</p><p className="mt-1">Pinned: {comparison.reference}</p><p>Latest: {comparison.current}</p></>:null}
      </div>}
    </div>}
  </section>;
}

function CompilerWorkspace({ rawLanguage, draftOwner }: { rawLanguage?: string; draftOwner: string }) {
  const hasLanguage = isLanguage(rawLanguage);
  const language: LanguageId = hasLanguage ? rawLanguage : "python";
  const meta = LANGUAGE_META[language];
  const location = useLocation();
  const examplesPage = /\/examples\/?$/.test(location.pathname);
  // Legacy unowned drafts cannot safely be attributed to the current account.
  // Leave them untouched, but never automatically import them into this workspace.
  const baseKey = `bountycode:public-compiler:v2:${draftOwner}:${language}`;
  const tabsKey = `${baseKey}:tabs`;
  const [tabs, setTabs] = useState(() => readTabs(tabsKey));
  const [activeTab, setActiveTab] = useState(() => {
    const saved = readDraft(`${baseKey}:active`, "main");
    return tabs.includes(saved) ? saved : "main";
  });
  const storageKey = activeTab === "main" ? baseKey : `${baseKey}:${activeTab}`;
  const starter = {code: meta.starter, stdin: language === "c" || language === "java" ? "41" : ""};
  const [initialProgram] = useState(() => readProgram(storageKey, activeTab === "main" ? starter : {code:"",stdin:""}));
  const [code, setCode] = useState(initialProgram.code);
  const [EditorComponent, setEditorComponent] = useState<ComponentType<EditorProps> | null>(null);
  const [fallbackFocused, setFallbackFocused] = useState(false);
  const [theme, setTheme] = useState(() => readDraft("bountycode:editor-theme", "vs-dark"));
  // The public workspace has one execution mode: the real isolated compiler.
  const [lastEngine, setLastEngine] = useState("");
  usePythonWarmup(examplesPage ? "" : language, code);
  const [stdin, setStdin] = useState(initialProgram.stdin);
  const [output, setOutput] = useState("");
  const [error, setError] = useState("");
  const [stderr, setStderr] = useState("");
  const [outputTruncated, setOutputTruncated] = useState(false);
  const [runSnapshot, setRunSnapshot] = useState<{code:string;stdin:string}|null>(null);
  const [runtimeTrace, setRuntimeTrace] = useState<CompilerRuntimeTrace | null>(null);
  const [capturedRun,setCapturedRun]=useState<CapturedPracticeRun|null>(null);
  const [pinnedRun,setPinnedRun]=useState<CapturedPracticeRun|null>(null);
  const [traceNotice, setTraceNotice] = useState("");
  const draftRevision = useRef(0);
  const executionStudio = draftOwner !== "guest" && !examplesPage;
  const resultIsStale = runSnapshot !== null && (runSnapshot.code !== code || runSnapshot.stdin !== stdin);
  const [running, setRunning] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [prepareMessage, setPrepareMessage] = useState("");
  const javaRuntimeConfigured =
    language === "java" &&
    import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS === "true" &&
    import.meta.env.VITE_BROWSER_JAVA_PREWARM === "true";
  // Java’s full runtime is large enough that preparation should start early.
  // Start installing it as soon as the visible compiler page opens.
  const [progress, setProgress] = useState<RuntimeProgress | null>(null);
  const [phase, setPhase] = useState<RuntimePhase>("connecting");
  const [runtimeMetrics, setRuntimeMetrics] = useState<RuntimeMetrics | null>(
    null,
  );
  const [runtimeProfile, setRuntimeProfile] = useState<RuntimeProfile | null>(
    null,
  );
  const abortRef = useRef<AbortController | null>(null);
  const terminalRef = useRef<HTMLElement | null>(null);
  const workspaceRef = useRef<HTMLDivElement | null>(null);
  const browserRunAbortRef = useRef<AbortController | null>(null);
  const runtimePrepareRef = useRef<AbortController | null>(null);
  const precompileRef = useRef<AbortController | null>(null);
  const startedPrecompileRef = useRef<{ controller: AbortController; source: string } | null>(null);
  const joinedPrecompileRef = useRef<AbortController | null>(null);
  const precompileTimerRef = useRef<number | undefined>(undefined);
  const latestDraft = useRef(code);
  const latestInput = useRef(stdin);
  const latestKey = useRef(storageKey);
  const typingRef = useRef<HTMLSpanElement | null>(null);
  const typingAnimationRef = useRef<gsap.core.Tween | null>(null);
  const draftTimer = useRef<ReturnType<typeof setTimeout> | undefined>(
    undefined,
  );
  const executionRef = useRef(0);
  const [runtimeReadyLanguage, setRuntimeReadyLanguage] =
    useState<LanguageId | null>(null);

  useEffect(() => {
    let mounted = true;
    void import("../components/CompilerEditor").then(({ CompilerEditor }) => {
      if (mounted) setEditorComponent(() => CompilerEditor);
    }).catch(() => { /* The lightweight editor remains usable if Monaco cannot load. */ });
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    const terminal = terminalRef.current;
    if (!terminal || (!running && !output && !error) || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    const animation = gsap.timeline();
    animation.fromTo(terminal, { borderTopColor: "#ff7c88" }, { borderTopColor: "var(--bf-accent)", duration: 0.65, ease: "power2.out" });
    animation.fromTo(terminal.querySelector(".bf-run-scene"), { opacity: 0.2, x: -18 }, { opacity: 1, x: 0, duration: 0.45, ease: "power3.out" }, 0);
    return () => { animation.kill(); };
  }, [running, output, error]);
  useEffect(() => {
    if (!workspaceRef.current || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    const context = gsap.context(() => {
      gsap.from(".bf-editor-pane, .bf-console", { opacity: 0, y: 12, duration: 0.45, stagger: 0.08, ease: "power2.out" });
    }, workspaceRef);
    return () => context.revert();
  }, []);

  const saveProgram = () => writeDraft(latestKey.current, JSON.stringify({code:latestDraft.current, stdin:latestInput.current}));
  const scheduleSave = () => {
    clearTimeout(draftTimer.current);
    draftTimer.current = setTimeout(saveProgram, 300);
  };
  const invalidateTrace = () => {
    draftRevision.current += 1;
    setRuntimeTrace(null);
    setTraceNotice("");
  };
  const updateInput = (value: string) => {
    if (value !== latestInput.current) invalidateTrace();
    latestInput.current = value;
    setStdin(value);
    scheduleSave();
  };
  const updateCode = (value: string) => {
    if (value !== latestDraft.current) {
      invalidateTrace();
      precompileRef.current?.abort("draft-edited");
    }
    latestDraft.current = value;
    setCode(value);
    if (typingRef.current && !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      typingAnimationRef.current?.kill();
      typingAnimationRef.current = gsap.fromTo(typingRef.current, { scaleX: 0.05, opacity: 1 }, { scaleX: 1, opacity: 0, duration: 0.7, ease: "power2.out" });
    }
    scheduleSave();
  };
  useEffect(() => {
    const flush = () => {
      clearTimeout(draftTimer.current);
      saveProgram();
    };
    window.addEventListener("pagehide", flush);
    return () => {
      window.removeEventListener("pagehide", flush);
      flush();
      executionRef.current += 1;
      abortRef.current?.abort();
      browserRunAbortRef.current?.abort();
      runtimePrepareRef.current?.abort();
      precompileRef.current?.abort();
      joinedPrecompileRef.current?.abort();
      typingAnimationRef.current?.kill();
    };
  }, [baseKey]);
  // Keep runtime preparation alive while the student edits. The immutable
  // compiler assets are much more expensive to load than a draft compile.
  useEffect(() => {
    runtimePrepareRef.current?.abort();
    runtimePrepareRef.current = null;
    setRuntimeReadyLanguage(null);
    setPrepareMessage("");
    setPreparing(false);
    // Only prewarm the chosen runtime on the actual compiler page. Leave
    // constrained devices in control of downloading when Run is pressed.
    const canAutoPrepare =
      !examplesPage && canBackgroundCompile() &&
      (language === "c" ||
        language === "cpp" ||
        language === "python" ||
        (language === "java" && javaRuntimeConfigured));
    if (!canAutoPrepare || !browserCompilerEnabled(language)) return;
    // Keep runtime preparation alive while editing; Run uses the same frame.
    const forcePrewarm = true;
    const controller = new AbortController();
    runtimePrepareRef.current = controller;
    setPreparing(true);
    setPhase("initializing");
    setPrepareMessage(
      `Preparing the full ${meta.name} compiler locally while you edit…`,
    );
    const prepare = forcePrewarm
      ? prepareBrowserRuntime(
          language,
          controller.signal,
          ({ loaded, total }) => {
            if (
              runtimePrepareRef.current !== controller ||
              controller.signal.aborted ||
              abortRef.current ||
              !total
            )
              return;
            setProgress({ loaded, total });
          },
          true,
        )
      : prepareBrowserRuntime(
          language,
          controller.signal,
          ({ loaded, total }) => {
            if (
              runtimePrepareRef.current !== controller ||
              controller.signal.aborted ||
              abortRef.current ||
              !total
            )
              return;
            setProgress({ loaded, total });
          },
        );
    void Promise.resolve(prepare)
      .then(() => {
        if (
          runtimePrepareRef.current === controller &&
          !controller.signal.aborted
        ) {
          setRuntimeReadyLanguage(language);
          if (!abortRef.current) {
            setProgress(null);
            setPrepareMessage(language === "python" ? "Python runtime warming in the background." : `${meta.name} runtime ready.`);
          }
        }
      })
      .catch((error) => {
        console.warn(
          "BountyForge full compiler prewarm failed",
          error instanceof Error ? error.message : error,
        );
        if (
          runtimePrepareRef.current === controller &&
          !controller.signal.aborted &&
          !abortRef.current
        ) {
          setProgress(null);
          setPrepareMessage("Runtime preparation failed. Run code to retry.");
        }
      })
      .finally(() => {
        if (runtimePrepareRef.current === controller) {
          runtimePrepareRef.current = null;
          setPreparing(false);
        }
      });
    return () => {
      controller.abort();
    };
  }, [language, meta.name, examplesPage, javaRuntimeConfigured]);

  // Compile a draft only after the runtime is ready. The Java bridge can
  // cancel an obsolete compile worker without dropping immutable assets.
  useEffect(() => {
    precompileRef.current?.abort();
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    precompileRef.current = null;
    // Only precompile actual standalone native/Java drafts after warmup.
    if (
      abortRef.current ||
      preparing ||
      examplesPage ||
      (language !== "c" && language !== "cpp" && !javaRuntimeConfigured) ||
      !browserCompilerEnabled(language) ||
      runtimeReadyLanguage !== language ||
      !isStandaloneProgram(language, code)
    )
      return;
    const controller = new AbortController();
    precompileRef.current = controller;
    const executionId = executionRef.current;
    setPrepareMessage(
      `Preparing this ${meta.name} draft locally while you edit…`,
    );
    const timer = window.setTimeout(() => {
      precompileTimerRef.current = undefined;
      // This is the explicit compiler page, so precompile the visible draft
      // even on constrained devices. Practice pages remain conservative, but
      // delaying this here makes the first complex Run pay initialization a
      // second time after the immutable runtime has already been installed.
      if (abortRef.current) {
        precompileRef.current = null;
        setPrepareMessage("");
        return;
      }
      startedPrecompileRef.current = { controller, source: code };
      void (async () => precompileBrowserCode(
        language,
        code,
        controller.signal,
        ({ loaded, total }) => {
          if (
            controller.signal.aborted ||
            executionId !== executionRef.current ||
            !total
          )
            return;
          setPrepareMessage(
            loaded === total
              ? `Compiling ${meta.name} draft…`
              : `Loading ${meta.name} compiler modules · ${Math.floor((100 * loaded) / total)}%`,
          );
        },
      ))()
        .then(() => {
          if (
            !controller.signal.aborted &&
            executionId === executionRef.current
          )
            setPrepareMessage(`${meta.name} draft ready.`);
        })
        .catch(() => {
          if (
            !controller.signal.aborted &&
            executionId === executionRef.current
          )
            setPrepareMessage("Preparation failed. Run code to retry.");
        })
        .finally(() => {
          if (precompileRef.current === controller)
            precompileRef.current = null;
          if (startedPrecompileRef.current?.controller === controller)
            startedPrecompileRef.current = null;
          if (joinedPrecompileRef.current === controller) {
            joinedPrecompileRef.current = null;
            if (abortRef.current) setPrepareMessage("");
          }
        });
    }, 1200);
    precompileTimerRef.current = timer;
    return () => {
      window.clearTimeout(timer);
      if (precompileTimerRef.current === timer)
        precompileTimerRef.current = undefined;
      // Once Run has adopted this exact draft, later edits must not cancel
      // compilation of the already submitted snapshot.
      if (joinedPrecompileRef.current !== controller) controller.abort();
    };
  }, [code, language, preparing, examplesPage, runtimeReadyLanguage, javaRuntimeConfigured]);
  // Never run a user's draft speculatively: execution starts exclusively
  // from Run or explicit trace.
  useEffect(() => {
    const suffix = examplesPage ? " Examples" : " — Free Online Compiler";
    const title = hasLanguage
      ? `${meta.name} Online Compiler${suffix} | BountyCode`
      : `Free Online Compiler | BountyCode`;
    document.title = title;
    const description = hasLanguage
      ? `Write, compile and run ${meta.name} online in your browser with BountyCode. No installation or signup required.`
      : "Write, compile and run C, C++, Python and Java online in your browser with BountyCode.";
    const route = `/compiler${hasLanguage ? `/${language}` : ""}${examplesPage ? "/examples" : ""}`;
    setMeta("description", description);
    setCanonical(`${CANONICAL_ORIGIN}${route}`);
    setProperty("og:title", title);
    setProperty("og:description", description);
    setProperty("og:url", `${CANONICAL_ORIGIN}${route}`);
    setMeta("bountycode-build", import.meta.env.VITE_BUILD_SHA || "local");
    const id = "bountycode-compiler-schema";
    document.getElementById(id)?.remove();
    const script = document.createElement("script");
    script.id = id;
    script.type = "application/ld+json";
    script.textContent = JSON.stringify({
      "@context": "https://schema.org",
      "@type": "SoftwareApplication",
      name: `${meta.name} Online Compiler`,
      applicationCategory: "DeveloperApplication",
      operatingSystem: "Web",
      offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
      url: window.location.href,
    });
    document.head.appendChild(script);
    return () => document.getElementById(id)?.remove();
  }, [examplesPage, hasLanguage, language, meta.name]);

  const run = async (requestTrace = false) => {
    // React state is committed asynchronously; the controller is the
    // synchronous single-flight guard for both clicks and keyboard shortcuts.
    if (abortRef.current) return;
    const started = startedPrecompileRef.current;
    const join = started && started.source === code &&
      started.controller === precompileRef.current && !started.controller.signal.aborted;
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    if (join) {
      // Run queues behind the exact in-flight draft compilation and then
      // consumes its cached program; do not throw away the warm frame.
      joinedPrecompileRef.current = started.controller;
      setPrepareMessage("Finishing draft compilation…");
    } else {
      precompileRef.current?.abort();
      if (!runtimePrepareRef.current) setPrepareMessage("");
    }
    precompileRef.current = null;
    const executionId = ++executionRef.current;
    const revision = draftRevision.current;
    const traceRequested = requestTrace && executionStudio;
    setRuntimeTrace(null);
    setCapturedRun(null);
    setTraceNotice(traceRequested ? "Collecting supported runtime events…" : "");
    const runStarted = performance.now();
    const controller = new AbortController();
    abortRef.current = controller;
    const browserController = new AbortController();
    browserRunAbortRef.current = browserController;
    controller.signal.addEventListener(
      "abort",
      () => browserController.abort(),
      { once: true },
    );
    setPreparing(false);
    setRunning(true);
    setOutput("");
    setError("");
    setStderr("");
    setOutputTruncated(false);
    setRunSnapshot({code,stdin});
    setProgress(null);
    setRuntimeMetrics(null);
    setRuntimeProfile(null);
    setPhase("connecting");
    try {
      setLastEngine("");
      const result = await runBrowserCode(
          language,
          code,
          stdin,
          browserController.signal,
          (p) => {
            if (
              executionId === executionRef.current &&
              !controller.signal.aborted
            )
              setProgress(p);
          },
          (nextPhase) => {
            if (
              executionId === executionRef.current &&
              !controller.signal.aborted
            )
              setPhase(nextPhase);
          },
          (metrics) => {
            if (
              executionId === executionRef.current &&
              !controller.signal.aborted
            )
              setRuntimeMetrics(metrics);
          },
          (profile) => {
            if (
              executionId === executionRef.current &&
              !controller.signal.aborted
            )
              setRuntimeProfile(profile);
          },
          false,
          traceRequested,
        );
      if (controller.signal.aborted || executionId !== executionRef.current)
        return;
      setLastEngine(
        result.engine === "server"
          ? "Server compiler"
          : result.engine === "quick"
            ? "Quick mode"
            : "Full compiler",
      );
      // A result can be shown as an earlier snapshot, but replay must not be
      // reattached after any draft edit, tab switch or cancellation.
      if (traceRequested && revision === draftRevision.current) {
        const trace = traceForActiveDraft(result, code, revision, draftRevision.current);
        if (trace) {
          setRuntimeTrace(trace);
          setTraceNotice("");
        } else {
          setTraceNotice("Observed trace is unavailable for this run. The actual compiler output and diagnostics are still shown.");
        }
      }
      if(executionStudio)setCapturedRun(capturePracticeRun(language,code,stdin,result));
      setOutput(result.stdout || (result.success ? "(program completed with no output)" : ""));
      setStderr(result.stderr || "");
      setOutputTruncated(Boolean(result.output_truncated));
      if (!result.success || result.compile_error || result.exit_code !== 0)
        setError(
          result.compile_error ||
            (result.exit_code !== 0 ? `Program exited with code ${result.exit_code}.` : "Program execution failed."),
        );
      void compilerApi
        .recordTelemetry({
          language,
          engine:
            result.engine === "server"
              ? "server"
              : result.engine === "quick"
                ? "quick"
                : "full",
          duration_ms: performance.now() - runStarted,
          lesson_path: location.pathname,
          success: result.success,
          quick_candidate: false,
          ...(result.engine === "server"
            ? { fallback_reason: "not_ready" as const }
            : {}),
        })
        .catch(() => {});
    } catch (err) {
      if (!controller.signal.aborted && executionId === executionRef.current) {
        setPhase("failed");
        if (traceRequested && revision === draftRevision.current) setTraceNotice("Observed trace is unavailable because the runtime did not return a result.");
        setError(
          err instanceof Error
            ? err.message
            : "The browser runtime could not execute this program.",
        );
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
        joinedPrecompileRef.current?.abort();
        joinedPrecompileRef.current = null;
      }
      if (browserRunAbortRef.current === browserController)
        browserRunAbortRef.current = null;
      if (!controller.signal.aborted && executionId === executionRef.current) {
        setRunning(false);
        setPrepareMessage("");
        setProgress(null);
      }
    }
  };
  const stop = () => {
    executionRef.current += 1;
    invalidateTrace();
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    abortRef.current?.abort();
    abortRef.current = null;
    browserRunAbortRef.current?.abort();
    browserRunAbortRef.current = null;
    runtimePrepareRef.current?.abort();
    runtimePrepareRef.current = null;
    precompileRef.current?.abort();
    precompileRef.current = null;
    joinedPrecompileRef.current?.abort();
    joinedPrecompileRef.current = null;
    setRuntimeReadyLanguage(null);
    setRunning(false);
    setPreparing(false);
    setPrepareMessage("");
    setProgress(null);
    setRuntimeMetrics(null);
    setRuntimeProfile(null);
    setPhase("cancelled");
  };
  const reset = () => {
    stop();
    updateCode(meta.starter);
    updateInput(starter.stdin);
    setLastEngine("");
    setOutput("");
    setError("");
    setStderr("");
    setOutputTruncated(false);
    setRunSnapshot(null);
    setCapturedRun(null);
    setPinnedRun(null);
    setPhase("connecting");
    removeDraft(storageKey);
  };
  const selectTab = (id: string) => {
    if (id === activeTab) return;
    invalidateTrace();
    if (abortRef.current) {
      stop();
    } else {
      // A tab change invalidates only the draft compile. Keep the shared
      // language runtime downloading or warm for the next Run.
      clearTimeout(precompileTimerRef.current);
      precompileTimerRef.current = undefined;
      precompileRef.current?.abort("draft-switched");
      precompileRef.current = null;
    }
    clearTimeout(draftTimer.current);
    saveProgram();
    const nextKey = id === "main" ? baseKey : `${baseKey}:${id}`;
    const nextProgram = readProgram(nextKey, id === "main" ? starter : {code:"",stdin:""});
    latestKey.current = nextKey;
    latestDraft.current = nextProgram.code;
    latestInput.current = nextProgram.stdin;
    setCode(nextProgram.code);
    setStdin(nextProgram.stdin);
    setActiveTab(id);
    writeDraft(`${baseKey}:active`, id);
    setOutput(""); setError(""); setStderr(""); setOutputTruncated(false); setRunSnapshot(null); setLastEngine("");
    if (!preparing) setPhase("connecting");
  };
  const addTab = () => {
    if (tabs.length >= 10) return;
    const id = `scratch-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
    const next = [...tabs, id];
    setTabs(next); writeDraft(tabsKey, JSON.stringify(next));
    selectTab(id);
  };
  const closeTab = (id: string) => {
    if (id === "main" || !window.confirm("Close this scratch tab and delete its saved code?")) return;
    if (id === activeTab) selectTab("main");
    const next = tabs.filter((tab) => tab !== id);
    setTabs(next); writeDraft(tabsKey, JSON.stringify(next));
    removeDraft(`${baseKey}:${id}`);
  };
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (!(event.ctrlKey || event.metaKey)) return;
      if (event.key === "Enter") {
        event.preventDefault();
        if (!running) void run();
      }
      if (event.key.toLowerCase() === "s") {
        event.preventDefault();
        clearTimeout(draftTimer.current);
        saveProgram();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [code, stdin, running, preparing, storageKey]);

  return (
    <div ref={workspaceRef} className="bf-studio" data-language={language} data-theme={theme}>
      <div className="sr-only" aria-live="polite">
        Runtime phase: {preparing ? "preparing" : phase}
        {runtimeMetrics ? `; runtime initialization ${runtimeMetrics.primed ? "started in advance" : runtimeMetrics.reused ? "reused" : "cold"}` : ""}
        {runtimeProfile ? `; profile ${Object.entries(runtimeProfile.phases).map(([name, ms]) => `${name} ${ms}ms`).join(", ")}` : ""}
      </div>
      <header className="bf-header">
        <a href="/" aria-label="BountyCode home" className="bf-brand">
          <img src="/assets/logo/bountycode-icon.svg" alt="" />
          <strong>BountyCode</strong>
        </a>
        <h1>Compiler</h1>
      </header>
      <main className="bf-main">
        <div className="bf-toolbar">
          <nav className="bf-languages" aria-label="Compiler languages">
            {languageIds.map((id) => (
              <Link key={id} to={`/compiler/${id}`} className="bf-language" data-lang={id} aria-current={id === language ? "page" : undefined}>
                {LANGUAGE_META[id].name}
              </Link>
            ))}
          </nav>
          <div className="bf-actions">
            <label className="bf-theme">Editor theme <select value={theme} onChange={(event) => { setTheme(event.target.value); writeDraft("bountycode:editor-theme", event.target.value); }}><option value="vs">Light</option><option value="vs-dark">Dark</option><option value="bounty-red">Kilo red</option><option value="hc-black">High contrast</option></select></label>
            <button type="button" className="bf-run" onClick={() => void run()} disabled={running}>
              {running ? <><RotateCcw size={16} className="bf-running-icon" /> Running…</> : <><Play size={16} fill="currentColor" /> Run code</>}
            </button>
            {executionStudio && <button type="button" className="bf-reset" onClick={() => void run(true)} disabled={running}>Run with trace</button>}
            {(running || preparing) && <button type="button" onClick={stop} className="bf-stop" aria-label="Stop execution"><Square size={13} fill="currentColor" /> Stop</button>}
            <button type="button" onClick={reset} className="bf-reset" aria-label="Reset code" title="Reset code"><RotateCcw size={16} /> Reset</button>
          </div>
        </div>
        {examplesPage && (
          <div className="bf-example">
            <span>{meta.examples[0].title}</span>
            <button type="button" onClick={() => { updateCode(meta.examples[0].code); updateInput(meta.examples[0].stdin); }}>Load example</button>
          </div>
        )}
        <div className="bf-split">
          <section className="bf-editor-pane" aria-label="Code editor">
            <div className="bf-tabs" aria-label="Open programs">
              {tabs.map((id, index) => <div className="bf-tab-group" key={id}>
                <button type="button" className="bf-tab" aria-pressed={id === activeTab} onClick={() => selectTab(id)}><span className="bf-file-dot" aria-hidden="true" />{id === "main" ? meta.filename : `Scratch ${index}`}</button>
                {id !== "main" && <button type="button" className="bf-tab-close" aria-label={`Close Scratch ${index}`} onClick={() => closeTab(id)}>×</button>}
              </div>)}
              <button type="button" className="bf-add-tab" onClick={addTab} disabled={tabs.length >= 10} aria-label="New scratch tab">+</button>
            </div>
            <div className="bf-editor-caption">Single-file programs · Run uses the active tab <span className="bf-typing-line" ref={typingRef} aria-hidden="true" /></div>
            <div className="bf-monaco">{EditorComponent && !fallbackFocused
              ? <EditorComponent key={activeTab} language={language} theme={theme} value={code} onChange={updateCode} />
              : <textarea className="bf-editor-fallback" aria-label="Source code" value={code} spellCheck={false} autoCapitalize="off" autoCorrect="off" onFocus={() => setFallbackFocused(true)} onBlur={() => setFallbackFocused(false)} onChange={(event) => updateCode(event.target.value)} />}</div>
          </section>
          <aside className="bf-console" aria-label="Input and output chamber">
            <section className="bf-input-panel">
              <div className="bf-panel-heading">
                <label htmlFor="compiler-stdin">Standard input</label>
                <button type="button" onClick={() => updateInput("")}>Clear</button>
              </div>
              <textarea id="compiler-stdin" value={stdin} onChange={(e) => updateInput(e.target.value)} placeholder="Enter input if needed" spellCheck={false} />
            </section>
            <section ref={terminalRef} className="bf-terminal" aria-label="Program output">
              <div className="bf-terminal-heading">
                <span><Terminal size={16} aria-hidden="true" /> Output</span>
                <span className="bf-terminal-status" data-state={running || preparing ? "busy" : error ? "error" : phase === "cancelled" ? "stopped" : lastEngine ? "done" : "idle"} role="status">
                  {running ? "Running" : preparing ? "Preparing" : error ? "Error" : phase === "cancelled" ? "Stopped" : lastEngine ? "Finished" : "Idle"}
                </span>
              </div>
              <div className="bf-run-scene" data-active={running || preparing} aria-hidden="true">
                <span className="bf-run-scene-line" />
                <span>{running ? phase.toUpperCase() : preparing ? "PREPARING" : error ? "NEEDS ATTENTION" : lastEngine ? "COMPLETE" : "READY"}</span>
              </div>
              {progress && progress.total > 0 && (
                <div className="bf-download-progress">
                  <span>Loading runtime · {Math.min(100, Math.round(100 * progress.loaded / progress.total))}%</span>
                  <progress aria-label="Runtime loading" value={Math.min(progress.loaded, progress.total)} max={progress.total} />
                </div>
              )}
              <pre aria-live="polite" className="bf-terminal-output">
                {output && <span className="bf-output-result">{output}</span>}
                {error && <span className="bf-output-error">{error}</span>}
                {stderr && <span className="bf-output-stderr" aria-label="Standard error">{stderr}</span>}
                {!output && !error && !stderr && <span className="bf-output-idle">{running ? "Executing your program…" : phase === "cancelled" ? "Execution stopped." : "Click Run code."}</span>}
              </pre>
              {outputTruncated && <p role="status" className="bf-output-notice">Output reached the runtime limit. Only the captured portion is shown.</p>}
              {resultIsStale && <div className="bf-output-notice">
                <p role="status">Source or input changed after Run. This output belongs to the earlier version.</p>
                <details><summary>Inspect executed source and input</summary>
                  <pre aria-label="Executed source">{runSnapshot.code}</pre>
                  <pre aria-label="Executed standard input">{runSnapshot.stdin || "(empty input)"}</pre>
                </details>
              </div>}
              <div className="bf-terminal-foot">
                {running ? "Using full compiler…" : lastEngine ? "Last run · " + lastEngine : "Browser runtime"}
              </div>
            </section>
            {prepareMessage && <p role="status" className="bf-preparation">{prepareMessage}</p>}
          </aside>
        </div>
        {executionStudio&&<CapturedRunComparisonPanel current={capturedRun} reference={pinnedRun} setReference={setPinnedRun} canPin={!running&&!resultIsStale}/>}
        {executionStudio && (runtimeTrace || traceNotice) && <section aria-label="Execution Studio" className="mt-4 rounded-2xl border border-[#dbe9df] bg-white p-4 text-[#17211b]">
          <h2 className="text-lg font-bold">Execution Studio</h2>
          <p className="mt-1 text-xs text-[#526158]">Trace events are bounded observations from this exact source and input. Browser practice does not grade your work.</p>
          {traceNotice && <p role="status" className="mt-3 text-sm">{traceNotice}</p>}
          {runtimeTrace && !resultIsStale && <Suspense fallback={<p role="status">Opening observed replay…</p>}>
            <RuntimeTheatre trace={runtimeTrace} source={runSnapshot?.code} />
          </Suspense>}
        </section>}
      </main>
    </div>
  );
}
