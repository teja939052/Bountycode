import {
  useEffect,
  useMemo,
  useRef,
  useState,
  lazy,
  Suspense,
  Component,
  type ReactNode,
  type ChangeEvent,
} from "react";
import "./publicCompilerStudio.css";
import { Link, Navigate, useLocation, useMatch } from "react-router-dom";
const Editor = lazy(() => import("@monaco-editor/react"));
class EditorBoundary extends Component<
  { children: ReactNode; fallback: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}
import {
  Download,
  ExternalLink,
  FileUp,
  Fullscreen,
  Keyboard,
  Play,
  RotateCcw,
  ShieldCheck,
  Square,
  Terminal,
  Upload,
  X,
  Eye,
  Sparkles,
  Pause,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import {
  browserCompilerEnabled,
  prepareBrowserRuntime,
  runBrowserCode,
  runBrowserVisualTrace,
  type RuntimeMetrics,
  type RuntimePhase,
  type RuntimeProfile,
  type RuntimeProgress,
} from "../services/browserCompiler";
import { compilerApi } from "../services/api/coding";
import { getAuthToken } from "../services/api/request";
import { hasSupabaseSession } from "../services/auth/supabaseClient";
import {
  analyzeCompilerVisualTrace,
  compilerVisualCodeHash,
  type CompilerVisualTrace,
} from "../services/compilerVisualization";
import { getCachedVisualTrace, putCachedVisualTrace } from "../services/compilerVisualCache";
import type { BrowserVisualRuntimeTrace } from "../services/browserCompiler";
import { recordBountyForgeEvidence } from "../services/bountyForgeEvidence";
const RuntimeTheatre = lazy(() => import("../components/bountyforge/RuntimeTheatre"));
const ParallelUniverse = lazy(() => import("../components/bountyforge/ParallelUniverse"));
const LearningBridge = lazy(() => import("../components/bountyforge/LearningBridge"));
const AlgorithmArena = lazy(() => import("../components/bountyforge/AlgorithmArena"));

type LanguageId = "c" | "cpp" | "python" | "java";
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
function hasServerCompilerSession() {
  return Boolean(getAuthToken()) || hasSupabaseSession();
}
export default function PublicCompiler() {
  const rawLanguage = useMatch("/compiler/:language/*")?.params.language;
  if (rawLanguage && !isLanguage(rawLanguage))
    return <Navigate to="/compiler" replace />;
  return (
    <CompilerWorkspace
      key={rawLanguage || "default"}
      rawLanguage={rawLanguage}
    />
  );
}

function CompilerWorkspace({ rawLanguage }: { rawLanguage?: string }) {
  const hasLanguage = isLanguage(rawLanguage);
  const language: LanguageId = hasLanguage ? rawLanguage : "python";
  const meta = LANGUAGE_META[language];
  const location = useLocation();
  const examplesPage = /\/examples\/?$/.test(location.pathname);
  const storageKey = `bountycode:public-compiler:${language}`;
  const [code, setCode] = useState(() => readDraft(storageKey, meta.starter));
  const [stdin, setStdin] = useState(() =>
    code === meta.starter && (language === "c" || language === "java")
      ? "41"
      : "",
  );
  const [output, setOutput] = useState("");
  const [lastRunMs, setLastRunMs] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [prepareMessage, setPrepareMessage] = useState("");
  const [progress, setProgress] = useState<RuntimeProgress | null>(null);
  const [phase, setPhase] = useState<RuntimePhase>("connecting");
  const [runtimeMetrics, setRuntimeMetrics] = useState<RuntimeMetrics | null>(
    null,
  );
  const [runtimeProfile, setRuntimeProfile] = useState<RuntimeProfile | null>(
    null,
  );
  const [visualOpen, setVisualOpen] = useState(true);
  const [visualizing, setVisualizing] = useState(false);
  const [visualTrace, setVisualTrace] = useState<CompilerVisualTrace | null>(
    null,
  );
  const [visualFrameIndex, setVisualFrameIndex] = useState(0);
  const [visualPlaying, setVisualPlaying] = useState(false);
  const [visualInterval, setVisualInterval] = useState(800);
  const [studioTheme, setStudioTheme] = useState<"ink" | "paper">("ink");
  const [runtimeVisualTrace, setRuntimeVisualTrace] = useState<BrowserVisualRuntimeTrace | null>(null);
  const [runtimeTraceLoading, setRuntimeTraceLoading] = useState(false);
  const [runtimeTraceError, setRuntimeTraceError] = useState("");
  const [fullscreen, setFullscreen] = useState(false);
  const [showShortcuts, setShowShortcuts] = useState(false);
  const [editor, setEditor] = useState<any>(null);
  const abortRef = useRef<AbortController | null>(null);
  const browserRunAbortRef = useRef<AbortController | null>(null);
  const runtimePrepareRef = useRef<AbortController | null>(null);
  const visualControllerRef = useRef<AbortController | null>(null);
  const runtimeTraceControllerRef = useRef<AbortController | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const workspaceRef = useRef<HTMLDivElement>(null);
  const visualStageRef = useRef<HTMLDivElement>(null);
  const latestDraft = useRef(code);
  const draftTimer = useRef<ReturnType<typeof setTimeout> | undefined>(
    undefined,
  );
  const [plainEditor, setPlainEditor] = useState(
    () =>
      typeof matchMedia === "function" &&
      matchMedia("(pointer: coarse)").matches,
  );
  const executionRef = useRef(0);

  const updateCode = (value: string) => {
    latestDraft.current = value;
    setCode(value);
    runtimeTraceControllerRef.current?.abort();
    visualControllerRef.current?.abort();
    setVisualTrace(null);
    setVisualPlaying(false);
    setRuntimeVisualTrace(null);
    setRuntimeTraceError("");
    clearTimeout(draftTimer.current);
    draftTimer.current = setTimeout(
      () => writeDraft(storageKey, latestDraft.current),
      300,
    );
  };
  useEffect(() => {
    const flush = () => {
      clearTimeout(draftTimer.current);
      writeDraft(storageKey, latestDraft.current);
    };
    window.addEventListener("pagehide", flush);
    return () => {
      window.removeEventListener("pagehide", flush);
      flush();
      executionRef.current += 1;
      abortRef.current?.abort();
      browserRunAbortRef.current?.abort();
      runtimePrepareRef.current?.abort();
      visualControllerRef.current?.abort();
      runtimeTraceControllerRef.current?.abort();
    };
  }, [storageKey]);
  // BountyForge's visual lens is advisory and asynchronous. It has its own
  // cancellation boundary, so editing or pressing Run never waits for it.
  useEffect(() => {
    if (!visualOpen) return;
    visualControllerRef.current?.abort();
    const controller = new AbortController();
    visualControllerRef.current = controller;
    setVisualizing(true);
    const analysisStartedAt = performance.now();
    const codeHash = compilerVisualCodeHash(code);
    const debounce = window.setTimeout(() => {
    void getCachedVisualTrace("guest-public-compiler", language, codeHash)
      .then((cached) => cached ?? analyzeCompilerVisualTrace({ language, source: code }, controller.signal))
      .then((trace) => {
        if (controller.signal.aborted) return;
        setVisualTrace(trace);
        setVisualFrameIndex(0);
        setVisualPlaying(false);
        void putCachedVisualTrace("guest-public-compiler", trace);
        void recordBountyForgeEvidence({
          runId: trace.runId,
          language,
          engine: "static",
          evidence: trace.evidence,
          eventCount: trace.events.length,
          complete: trace.complete,
          truncated: false,
          analysisMs: performance.now() - analysisStartedAt,
          unsupportedConstruct: trace.syntaxNodes.some((node) => node.kind === "unsupported"),
        });
      })
      .catch((analysisError) => {
        if (!controller.signal.aborted)
          console.warn("BountyForge visual analysis failed", analysisError);
      })
      .finally(() => {
        if (visualControllerRef.current === controller) {
          visualControllerRef.current = null;
          setVisualizing(false);
        }
      });
    }, 180);
    return () => { window.clearTimeout(debounce); controller.abort(); };
  }, [code, language, visualOpen]);
  useEffect(() => {
    if (!visualPlaying || !visualTrace?.frames.length) return;
    const timer = window.setInterval(() => {
      setVisualFrameIndex((current) => {
        if (current >= visualTrace.frames.length - 1) {
          setVisualPlaying(false);
          return current;
        }
        return current + 1;
      });
    }, visualInterval);
    return () => window.clearInterval(timer);
  }, [visualPlaying, visualTrace, visualInterval]);
  // Start the real selected-language toolchain at arrival, independently
  // from editor loading and draft contents. Never execute a draft implicitly.
  useEffect(() => {
    if (examplesPage || !browserCompilerEnabled(language)) return;
    const controller = new AbortController();
    let started = false;
    const start = () => {
      if (started || controller.signal.aborted || document.hidden || abortRef.current || navigator.onLine === false) return;
      started = true;
      runtimePrepareRef.current = controller;
      setPreparing(true);
      setPrepareMessage("Preparing execution…");
      void prepareBrowserRuntime(language, controller.signal, ({ loaded, total }) => {
        if (runtimePrepareRef.current === controller && !controller.signal.aborted && !abortRef.current && total) setProgress({ loaded, total });
      }, true).then(() => {
        if (runtimePrepareRef.current === controller && !controller.signal.aborted && !abortRef.current) {
          setProgress(null);
          setPrepareMessage(language === "python" ? "" : "Ready to run.");
        }
      }).catch(() => {
        if (runtimePrepareRef.current === controller && !controller.signal.aborted && !abortRef.current) {
          setProgress(null);
          setPrepareMessage("Preparation interrupted. Run to retry.");
        }
      }).finally(() => {
        if (runtimePrepareRef.current === controller) {
          runtimePrepareRef.current = null;
          setPreparing(false);
        }
      });
    };
    start();
    document.addEventListener("visibilitychange", start);
    window.addEventListener("online", start);
    return () => {
      document.removeEventListener("visibilitychange", start);
      window.removeEventListener("online", start);
      controller.abort();
    };
  }, [examplesPage, language]);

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

  const currentExample = useMemo(() => meta.examples[0], [meta.examples]);
  const activeVisualFrame = visualTrace?.frames[visualFrameIndex] ?? null;
  useEffect(() => {
    const stage = visualStageRef.current;
    if (!stage || !activeVisualFrame || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let cancelled = false;
    void import("gsap").then(({ gsap }) => {
      if (cancelled || !visualStageRef.current) return;
      gsap.fromTo(stage.querySelectorAll("[data-trace-cell]"), { y: 10, opacity: .45, scale: .94 }, { y: 0, opacity: 1, scale: 1, duration: .38, stagger: .045, ease: "power2.out", overwrite: true });
      gsap.fromTo(stage.querySelector(".bf-event-strip"), { y: 6, opacity: .65 }, { y: 0, opacity: 1, duration: .3, ease: "power2.out", overwrite: true });
    });
    return () => { cancelled = true; };
  }, [activeVisualFrame]);
  useEffect(() => {
    if (!editor?.createDecorationsCollection || !activeVisualFrame?.line || !visualOpen) return;
    const line = activeVisualFrame.line;
    const decoration = editor.createDecorationsCollection([{
      range: {startLineNumber: line, startColumn: 1, endLineNumber: line, endColumn: 1},
      options: {isWholeLine: true, className: "bf-active-source", glyphMarginClassName: "bf-active-gutter"},
    }]);
    editor.revealLineInCenterIfOutsideViewport?.(line);
    return () => decoration.clear();
  }, [editor, activeVisualFrame?.line, visualOpen]);
  const captureRuntimeTrace = async () => {
    if (runtimeTraceLoading) return;
    runtimeTraceControllerRef.current?.abort();
    const controller = new AbortController();
    runtimeTraceControllerRef.current = controller;
    setRuntimeTraceLoading(true);
    setRuntimeTraceError("");
    try {
      const trace = await runBrowserVisualTrace(language, code, stdin, controller.signal);
      if (!controller.signal.aborted) {
        setRuntimeVisualTrace(trace);
        void recordBountyForgeEvidence({
          runId: `runtime-${compilerVisualCodeHash(code)}`,
          language,
          engine: trace.engine ?? "full",
          evidence: trace.evidence,
          eventCount: trace.events.length,
          complete: trace.complete,
          truncated: trace.truncated,
          executionMs: trace.executionMs,
          cacheHit: Boolean(trace.profile?.phases.programCacheHit || trace.profile?.phases.classCacheHit),
        });
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        setRuntimeTraceError(error instanceof Error ? error.message : "Runtime visual evidence is unavailable for this draft.");
        void recordBountyForgeEvidence({
          runId: `runtime-${compilerVisualCodeHash(code)}`,
          language,
          engine: "full",
          evidence: "runtime-trace",
          eventCount: 0,
          complete: false,
          truncated: false,
          workerFailure: true,
        });
      }
    } finally {
      if (runtimeTraceControllerRef.current === controller) {
        runtimeTraceControllerRef.current = null;
        setRuntimeTraceLoading(false);
      }
    }
  };
  const run = async () => {
    // React state is committed asynchronously; the controller is the
    // synchronous single-flight guard for both clicks and keyboard shortcuts.
    if (abortRef.current) return;
    // Run joins the already-started preparation; no duplicate download.
    runtimeTraceControllerRef.current?.abort();
    if (!runtimePrepareRef.current) setPrepareMessage("");
    const executionId = ++executionRef.current;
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
    setLastRunMs(null);
    setOutput("");
    setError("");
    setProgress(null);
    setRuntimeMetrics(null);
    setRuntimeProfile(null);
    setPhase("connecting");
    try {
      const serverAvailable = hasServerCompilerSession() && navigator.onLine !== false;
      // One real compiler path; only infrastructure failure can trigger
      // an authenticated server fallback.
      const useServerFirst = serverAvailable && !browserCompilerEnabled(language);
      const startBrowserRun = () =>
        runBrowserCode(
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
        );
      const runServerFallback = async () => {
        // There is no concurrent browser job. Do not abort its controller:
        // an unsuccessful server attempt must still permit a local retry.
        runtimePrepareRef.current?.abort();
        setPrepareMessage("Running on the server compiler…");
        setPhase("executing");
        const started = performance.now();
        const server = await compilerApi.executeCode({
          code,
          language,
          stdin,
          timeout: 10,
          signal: controller.signal,
        });
        return {
          engine: "server" as const,
          success: Boolean(server.success),
          stdout: String(server.stdout ?? server.output ?? ""),
          stderr: String(server.stderr ?? server.error ?? ""),
          compile_error: server.success
            ? undefined
            : String(server.error ?? ""),
          exit_code: server.success ? 0 : 1,
          execution_time: Number(
            server.execution_time_ms ?? performance.now() - started,
          ),
          source: "server-practice" as const,
          verified: false as const,
        };
      };
      let result;
      if (useServerFirst) {
        try {
          result = await runServerFallback();
        } catch (error) {
          if (controller.signal.aborted || !browserCompilerEnabled(language)) throw error;
          setPrepareMessage("Server unavailable. Trying the local compiler…");
          result = await startBrowserRun();
        }
      } else {
        // Never retry a real programme error or timeout on the server.
        try {
          result = await startBrowserRun();
        } catch (error) {
          const message = error instanceof Error ? error.message : "";
          const infrastructureFailure = /browser runtime (?:unavailable|did not initialize|exceeded its preparation deadline)|browser compiler host is not configured|compiler queue deadline exceeded/i.test(message);
          if (controller.signal.aborted || !serverAvailable || !infrastructureFailure) throw error;
          result = await runServerFallback();
        }
      }
      if (controller.signal.aborted || executionId !== executionRef.current)
        return;
      const elapsedMs = Math.round(performance.now() - runStarted);
      setLastRunMs(elapsedMs);
      setOutput(result.stdout || "(program completed with no output)");
      if (result.stderr || result.compile_error || result.exit_code !== 0)
        setError(
          result.compile_error ||
            result.stderr ||
            `Program exited with code ${result.exit_code}.`,
        );
      void compilerApi
        .recordTelemetry({
          language,
          engine: result.engine === "server" ? "server" : "full",
          duration_ms: elapsedMs,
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
        setError(
          err instanceof Error
            ? err.message
            : "The browser runtime could not execute this program.",
        );
      }
    } finally {
      if (abortRef.current === controller) abortRef.current = null;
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
    visualControllerRef.current?.abort();
    visualControllerRef.current = null;
    runtimeTraceControllerRef.current?.abort();
    abortRef.current?.abort();
    abortRef.current = null;
    browserRunAbortRef.current?.abort();
    browserRunAbortRef.current = null;
    runtimePrepareRef.current?.abort();
    runtimePrepareRef.current = null;
    setRunning(false);
    setLastRunMs(null);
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
    setStdin(language === "c" || language === "java" ? "41" : "");
    setOutput("");
    setError("");
    removeDraft(storageKey);
  };
  const download = () => {
    const url = URL.createObjectURL(new Blob([code], { type: "text/plain" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = meta.filename;
    a.click();
    URL.revokeObjectURL(url);
  };
  const upload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    event.target.value = "";
    if (file.size > 120000) {
      setError("Source file exceeds the 120 KB upload limit.");
      return;
    }
    const reader = new FileReader();
    reader.onerror = () => setError("Could not read the source file.");
    reader.onload = () => updateCode(String(reader.result || ""));
    reader.readAsText(file);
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
        writeDraft(storageKey, latestDraft.current);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [code, stdin, running, preparing, storageKey]);

  return (
    <div className="bf-studio min-h-screen bg-[#f7faf7] text-[#17211b]">
      <div className="sr-only" aria-live="polite">
        Runtime phase:{" "}
        {preparing
          ? "preparing"
          : phase === "initializing" && !running
            ? prepareMessage
            : phase}
        {runtimeMetrics
          ? `; runtime initialization ${runtimeMetrics.primed ? "started in advance" : runtimeMetrics.reused ? "reused" : "cold"}`
          : ""}
        {runtimeProfile
          ? `; profile ${Object.entries(runtimeProfile.phases)
              .map(([name, value]) => `${name} ${value}${name.endsWith("Ms") ? "ms" : name.endsWith("Bytes") ? " bytes" : ""}`)
              .join(", ")}`
          : ""}
      </div>
      <header className="border-b border-[#dfe9e2] bg-white/90 backdrop-blur sticky top-0 z-30">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <a
            href="/"
            className="flex items-center gap-3"
            aria-label="BountyCode home"
          >
            <img
              src="/assets/logo/bountycode-icon.svg"
              className="h-9 w-9"
              alt=""
            />
            <span className="font-display text-lg font-extrabold tracking-tight">
              bounty<span className="text-[#1f7a5c]">code</span>
              <i className="text-[#d6a553]">.</i>
            </span>
          </a>
          <nav className="hidden items-center gap-6 text-sm font-semibold text-[#526158] md:flex">
            <a href="/#learning" className="hover:text-[#1f7a5c]">
              Learn
            </a>
            <a href="/prepare" className="hover:text-[#1f7a5c]">
              Prepare
            </a>
            <span className="text-[#1f7a5c]">Online Compiler</span>
          </nav>
          <div className="flex items-center gap-2">
            <a
              href="/login"
              className="hidden rounded-full px-3 py-2 text-sm font-semibold text-[#526158] hover:bg-[#eef6f0] sm:inline-flex"
            >
              Sign in
            </a>
            <a
              href="/register"
              className="rounded-full bg-[#1f7a5c] px-4 py-2 text-sm font-bold text-white hover:bg-[#185d46]"
            >
              Start learning
            </a>
          </div>
        </div>
      </header>
      <main className="bf-main mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:py-12">
        <div className="bf-intro mb-8 flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.24em] text-[#1f7a5c]">
              Powered by BountyForge
            </p>
            <h1 className="max-w-3xl text-4xl font-black tracking-tight sm:text-5xl">
              {hasLanguage ? meta.name : "Free"} online compiler
            </h1>
            <p className="mt-3 max-w-2xl text-base leading-7 text-[#5f6e65]">
              Write, compile and execute {meta.name}. Run code to see results;
              official assessment grading remains server-verified.
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs font-semibold text-[#526158]">
            <span className="rounded-full border border-[#cfe2d4] bg-white px-3 py-2">
              No installation
            </span>
            <span className="rounded-full border border-[#cfe2d4] bg-white px-3 py-2">
              No signup
            </span>
            <span className="rounded-full border border-[#cfe2d4] bg-white px-3 py-2">
              Four languages
            </span>
          </div>
        </div>
        <div
          className="bf-languages mb-5 flex flex-wrap gap-2"
          aria-label="Compiler languages"
        >
          {languageIds.map((id) => (
            <Link
              key={id}
              to={examplesPage ? `/compiler/${id}/examples` : `/compiler/${id}`}
              className={`rounded-full border px-4 py-2 text-sm font-bold transition ${id === language && hasLanguage ? "border-[#1f7a5c] bg-[#1f7a5c] text-white" : "border-[#cfe2d4] bg-white text-[#526158] hover:border-[#1f7a5c] hover:text-[#1f7a5c]"}`}
            >
              {LANGUAGE_META[id].name}
            </Link>
          ))}
          <a
            href={`/compiler/${language}/examples`}
            className="ml-auto inline-flex items-center gap-2 rounded-full border border-[#d6e4da] bg-white px-4 py-2 text-sm font-bold text-[#526158] hover:border-[#1f7a5c] hover:text-[#1f7a5c]"
          >
            Examples <ExternalLink size={15} />
          </a>
        </div>
        {examplesPage && (
          <section className="mb-6 rounded-3xl border border-[#dbe9df] bg-white p-5 shadow-sm">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#b57b2d]">
              {meta.name} examples
            </p>
            <h2 className="mt-2 text-2xl font-black">
              Start with a small, working idea.
            </h2>
            <p className="mt-2 text-sm text-[#5f6e65]">
              Read the example, change it, then run it. The same workspace
              powers independent practice inside BountyCode.
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="font-bold">{currentExample.title}</h3>
                <p className="text-sm text-[#5f6e65]">
                  {currentExample.description}
                </p>
              </div>
              <button
                onClick={() => {
                  updateCode(currentExample.code);
                  setStdin(currentExample.stdin);
                }}
                className="rounded-full bg-[#eef6f0] px-4 py-2 text-sm font-bold text-[#1f7a5c]"
              >
                Open example
              </button>
            </div>
          </section>
        )}
        <div className={`bf-split ${visualOpen ? "" : "bf-split-closed"}`} data-studio-theme={studioTheme}>
        <section
          ref={workspaceRef}
          className={`bf-editor-pane overflow-hidden rounded-3xl border border-[#cfe2d4] bg-white shadow-[0_24px_70px_rgba(30,79,54,0.12)] ${fullscreen ? "fixed inset-3 z-50 flex flex-col" : ""}`}
        >
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e3ece5] bg-[#fbfdfb] px-4 py-3">
            <div className="flex items-center gap-3">
              <span
                className="h-3 w-3 rounded-full"
                style={{ background: meta.accent }}
              />
              <strong>{meta.filename}</strong>
              <button
                type="button"
                onClick={() => setPlainEditor((v) => !v)}
                className="text-xs underline"
              >
                {plainEditor ? "Advanced editor" : "Light editor"}
              </button>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={() => fileInput.current?.click()}
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1.5 text-xs font-bold text-[#526158] hover:bg-[#eef6f0]"
              >
                <Upload size={14} /> Upload
              </button>
              <input
                ref={fileInput}
                type="file"
                accept=".c,.h,.cpp,.cc,.py,.java,.txt"
                onChange={upload}
                className="hidden"
              />
              <button
                onClick={download}
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1.5 text-xs font-bold text-[#526158] hover:bg-[#eef6f0]"
              >
                <Download size={14} /> Download
              </button>
              <button
                type="button"
                onClick={() => setVisualOpen(true)}
                className={`inline-flex items-center gap-1 rounded-lg px-2 py-1.5 text-xs font-bold ${visualOpen ? "bg-[#e7f4ea] text-[#1f7a5c]" : "text-[#526158] hover:bg-[#eef6f0]"}`}
                aria-label="Open BountyForge visual lens"
              >
                <Eye size={14} /> Visualize
              </button>
              <button
                onClick={() => setShowShortcuts(true)}
                className="rounded-lg p-1.5 text-[#526158] hover:bg-[#eef6f0]"
                aria-label="Keyboard shortcuts"
              >
                <Keyboard size={16} />
              </button>
              <button type="button" onClick={() => setStudioTheme((theme) => theme === "ink" ? "paper" : "ink")} aria-label="Change editor background" className="rounded-lg border border-[#64748b] px-2 py-1 text-xs font-bold">{studioTheme === "ink" ? "Paper" : "Ink"}</button>
              <button
                onClick={() => setFullscreen((v) => !v)}
                className="rounded-lg p-1.5 text-[#526158] hover:bg-[#eef6f0]"
                aria-label="Toggle fullscreen"
              >
                {fullscreen ? <Square size={16} /> : <Fullscreen size={16} />}
              </button>
            </div>
          </div>
          <div className={`bf-editor-stack grid min-h-[560px] ${fullscreen ? "flex-1" : ""}`}>
            <div className="min-h-[420px] border-b border-[#e3ece5] bg-[#fbfdfb] lg:border-b-0 lg:border-r">
              {plainEditor ? (
                <textarea
                  aria-label="Source code"
                  spellCheck={false}
                  autoCapitalize="off"
                  value={code}
                  onChange={(e) => updateCode(e.target.value)}
                  className="min-h-[420px] h-full w-full resize-y bg-white p-4 font-mono text-sm outline-none"
                />
              ) : (
                <EditorBoundary
                  fallback={
                    <textarea
                      aria-label="Source code"
                      spellCheck={false}
                      value={code}
                      onChange={(e) => updateCode(e.target.value)}
                      className="min-h-[420px] w-full p-4 font-mono text-sm"
                    />
                  }
                >
                  <Suspense
                    fallback={
                      <textarea
                        aria-label="Source code"
                        spellCheck={false}
                        value={code}
                        onChange={(e) => updateCode(e.target.value)}
                        className="min-h-[420px] w-full p-4 font-mono text-sm"
                      />
                    }
                  >
                    <Editor
                      height={fullscreen ? "100%" : "560px"}
                      language={language === "cpp" ? "cpp" : language}
                      theme={studioTheme === "paper" ? "vs" : "vs-dark"}
                      value={code}
                      onChange={(value) => updateCode(value ?? "")}
                      onMount={setEditor}
                      options={{
                        minimap: { enabled: false },
                        fontSize: 14,
                        padding: { top: 18 },
                        automaticLayout: true,
                        tabSize: 4,
                        scrollBeyondLastLine: false,
                        wordWrap: "on",
                      }}
                    />
                  </Suspense>
                </EditorBoundary>
              )}
            </div>
          </div>
        </section>
        {visualOpen && (
          <section className="bf-visual-pane mt-5 overflow-hidden rounded-3xl border border-[#cfe2d4] bg-white shadow-sm" aria-label="BountyForge visual lens">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e3ece5] bg-[#fbfdfb] px-5 py-4">
              <div className="bf-identity"><span className="bf-forge-mark" aria-hidden="true">⌁</span><div><p className="text-xs font-black uppercase tracking-[0.2em]">BountyForge</p><h2 className="mt-1 text-xl font-black">Follow the change.</h2></div></div>
              <div className="flex items-center gap-2"><span className="rounded-full border border-[#d6a553]/40 bg-[#fff8e8] px-3 py-1 text-[11px] font-bold text-[#8a5a22]">Static code lens</span><button type="button" onClick={() => setVisualOpen(false)} className="rounded-lg p-1.5 text-[#526158] hover:bg-[#eef6f0]" aria-label="Close BountyForge visual lens"><X size={17} /></button></div>
            </div>
            <div className="border-b border-[#e3ece5] bg-[#f7faf7] px-5 py-3 text-sm text-[#526158]">Run stays independent and fast. This lens is deterministic, bounded and advisory; it does not replace execution, hidden tests or server-authoritative grading.</div>
            <div className="flex flex-wrap items-center gap-3 border-b border-[#e3ece5] px-5 py-3"><button type="button" onClick={() => void captureRuntimeTrace()} disabled={runtimeTraceLoading || !browserCompilerEnabled(language)} className="inline-flex items-center gap-2 rounded-lg border border-[#1f7a5c] px-3 py-2 text-xs font-bold text-[#1f7a5c] hover:bg-[#e7f4ea] disabled:cursor-not-allowed disabled:opacity-50">{runtimeTraceLoading ? "Capturing runtime evidence…" : "Capture actual runtime trace"}</button><span className="text-xs text-[#718077]">Runtime evidence is bounded. Variable and source-line tracing depend on the language.</span>{runtimeTraceError && <span role="alert" className="text-xs font-semibold text-[#a33a2b]">{runtimeTraceError}</span>}</div>
            {visualizing && <div className="px-5 py-8 text-sm font-semibold text-[#526158]" role="status">Building a visual replay off the execution path…</div>}
            {!visualizing && visualTrace && activeVisualFrame && (
              <div ref={visualStageRef} className="bf-visual-content grid gap-5 p-5">
                <div>
                  <div className="flex items-center justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-[0.18em] text-[#718077]">Execution lens · {visualTrace.frames.length} bounded frames</p><h3 className="mt-1 text-lg font-black">{activeVisualFrame.title}</h3></div><span className={`rounded-full px-3 py-1 text-[11px] font-bold ${activeVisualFrame.kind === "error" ? "bg-[#fff0ed] text-[#a33a2b]" : "bg-[#e7f4ea] text-[#1f7a5c]"}`}>{activeVisualFrame.kind}</span></div>
                  <p className="mt-2 text-sm leading-6 text-[#526158]">{activeVisualFrame.detail}</p>
                  <div className="bf-source-ribbon"><span>{activeVisualFrame.line ? `L${activeVisualFrame.line}` : "SOURCE"}</span><code>{activeVisualFrame.line ? code.split("\n")[activeVisualFrame.line - 1] : "Select a supported trace to follow its source."}</code></div>
                  <div className="bf-event-strip" aria-label="Execution event"><div><span>LINE</span><strong>{activeVisualFrame.line ?? "—"}</strong></div><div><span>OPERATION</span><strong>{activeVisualFrame.event?.label ?? activeVisualFrame.title}</strong></div><div><span>STATE</span><strong>{Object.keys(activeVisualFrame.variables).length ? `${Object.keys(activeVisualFrame.variables).length} values tracked` : "No state emitted"}</strong></div></div>
                  <div className="mt-4 flex items-center gap-2" aria-label="Execution Cinema controls"><button type="button" onClick={() => { setVisualPlaying(false); setVisualFrameIndex((index) => Math.max(0, index - 1)); }} className="rounded-lg border border-[#dbe9df] p-2" aria-label="Previous visual frame"><ChevronLeft size={15} /></button><button type="button" onClick={() => setVisualPlaying((playing) => !playing)} className="inline-flex items-center gap-2 rounded-lg bg-[#1f7a5c] px-3 py-2 text-xs font-bold text-white" aria-label={visualPlaying ? "Pause visual replay" : "Play visual replay"}>{visualPlaying ? <Pause size={14} /> : <Play size={14} />} {visualPlaying ? "Pause" : "Play"}</button><button type="button" onClick={() => { setVisualPlaying(false); setVisualFrameIndex((index) => Math.min(visualTrace.frames.length - 1, index + 1)); }} className="rounded-lg border border-[#dbe9df] p-2" aria-label="Next visual frame"><ChevronRight size={15} /></button><span className="text-xs">Frame {visualFrameIndex + 1} / {visualTrace.frames.length}</span></div>
                  <div className="bf-timeline"><input aria-label="Visual replay position" type="range" min={0} max={Math.max(0, visualTrace.frames.length - 1)} value={visualFrameIndex} onChange={e => {setVisualPlaying(false); setVisualFrameIndex(Number(e.target.value));}} /><label>Speed <select aria-label="Visual replay speed" value={visualInterval} onChange={e => setVisualInterval(Number(e.target.value))}><option value={1600}>0.5×</option><option value={800}>1×</option><option value={400}>2×</option></select></label></div>
                  <div className="mt-5 flex flex-wrap gap-2" aria-label="Visual replay frames">{visualTrace.frames.map((item, index) => <button key={item.id} type="button" onClick={() => setVisualFrameIndex(index)} className={`rounded-full border px-3 py-1.5 text-xs font-bold ${index === visualFrameIndex ? "border-[#1f7a5c] bg-[#1f7a5c] text-white" : "border-[#dbe9df]"}`}>{index + 1}. {item.title}</button>)}</div>
                </div>
                <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4"><p className="text-xs font-black uppercase tracking-[0.18em]">Memory landscape</p>{activeVisualFrame.array ? <div className="bf-memory mt-4 flex flex-wrap gap-2">{activeVisualFrame.array.values.map((value, index) => <div key={index} data-active={activeVisualFrame.array?.activeIndex === index} data-trace-cell className="min-w-14 rounded-xl border p-2 text-center"><div className="font-mono text-xs">[{index}]</div><div className="mt-1 font-mono font-black">{value}</div></div>)}</div> : <p className="mt-4 text-sm">No memory structure is supported by this lens yet.</p>}{Object.entries(activeVisualFrame.variables).length > 0 && <div className="mt-4 grid gap-2 sm:grid-cols-2">{Object.entries(activeVisualFrame.variables).map(([name,value]) => <div key={name} data-trace-cell className="rounded-lg border border-[#456181] bg-[#253957] px-3 py-2 font-mono text-xs"><span className="text-[#9fb2d0]">{name}</span><strong className="ml-2 text-[#ffbf47]">{value}</strong></div>)}</div>}<details className="mt-5 border-t border-[#304866] pt-4"><summary className="cursor-pointer text-xs font-bold text-[#8fc8ff]">AST, error chain and deeper learning tools</summary><div className="mt-3 space-y-3">{visualTrace.diagnostics.length > 0 && <p className="text-sm">{visualTrace.diagnostics.join(" ")}</p>}{visualTrace.suggestion && <button type="button" onClick={() => updateCode(visualTrace.suggestion!.code)} className="rounded-lg bg-[#386bff] px-3 py-2 text-xs font-bold text-white">Apply: {visualTrace.suggestion.title}</button>}<div className="flex flex-wrap gap-2">{visualTrace.syntaxNodes.map(node => <button key={node.id} type="button" onClick={() => {const next=visualTrace.frames.findIndex(frame => frame.line === node.line); if(next>=0) setVisualFrameIndex(next);}} className="rounded-lg border border-[#456181] px-2 py-1 text-xs text-[#e8f0ff]">{node.kind} · L{node.line}</button>)}</div>{visualTrace.causalChain.map(cause => <p key={cause.id} className="text-xs">{cause.title}: {cause.detail}</p>)}<p className="text-xs">{visualTrace.evidence} · draft {visualTrace.codeHash}</p><Suspense fallback={<div role="status">Preparing visual layers…</div>}><ParallelUniverse trace={visualTrace} /><LearningBridge trace={visualTrace} authenticated={hasServerCompilerSession()} />{runtimeVisualTrace && <RuntimeTheatre trace={runtimeVisualTrace} />}<AlgorithmArena source={code} trace={visualTrace} runtimeTrace={runtimeVisualTrace} /></Suspense></div></details></div>
              </div>
            )}
          </section>
        )}
        <aside className="bf-console flex flex-col bg-white" aria-label="Input and output chamber">
              <div className="border-b border-[#e3ece5] p-4">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="compiler-stdin"
                    className="flex items-center gap-2 text-sm font-bold"
                  >
                    <Terminal size={16} className="text-[#1f7a5c]" /> Test input
                  </label>
                  <button
                    onClick={() => setStdin("")}
                    className="text-xs font-bold text-[#718077] hover:text-[#1f7a5c]"
                  >
                    Clear
                  </button>
                </div>
                <textarea
                  id="compiler-stdin"
                  value={stdin}
                  onChange={(e) => setStdin(e.target.value)}
                  placeholder="Enter a test case as standard input…"
                  className="mt-3 min-h-24 w-full resize-y rounded-xl border border-[#dbe9df] bg-[#fbfdfb] p-3 font-mono text-sm outline-none focus:border-[#1f7a5c]"
                />
              </div>
              <div className="flex items-center justify-between border-b border-[#e3ece5] p-4">
                <span className="text-sm font-bold">Output</span>
                {!running && lastRunMs !== null && <span className="text-xs font-semibold tabular-nums text-[#526158]" aria-label="Run response time">{lastRunMs} ms</span>}
                {progress && (
                  <span className="text-xs font-semibold text-[#1f7a5c]">
                    Loading{" "}
                    {Math.round(
                      (progress.loaded / Math.max(progress.total, 1)) * 100,
                    )}
                    %
                  </span>
                )}
              </div>
              <pre
                aria-live="polite"
                className="min-h-40 flex-1 whitespace-pre-wrap break-words bg-[#17211b] p-4 font-mono text-sm text-[#e8f5eb]"
              >
                {output ||
                  (!error && (
                    <span className="text-[#9eb3a5]">
                      Run your program to see output here.
                    </span>
                  ))}
                {error && <span className="block text-[#ffb4a8]">{error}</span>}
              </pre>
              {prepareMessage && <p role="status" className="px-4 py-2 text-xs text-[#526158]">{prepareMessage}</p>}
              <div className="flex gap-2 border-t border-[#e3ece5] p-4">
                <button
                  onClick={run}
                  disabled={running}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-[#1f7a5c] px-4 py-3 text-sm font-bold text-white hover:bg-[#185d46] disabled:cursor-wait disabled:opacity-60"
                >
                  {running ? (
                    <>
                      <RotateCcw size={16} className="animate-spin" /> Running…
                    </>
                  ) : (
                    <>
                      <Play size={16} fill="currentColor" /> Run code
                    </>
                  )}
                </button>
                {(running || preparing) && (
                  <button
                    onClick={stop}
                    className="rounded-xl border px-3"
                    aria-label="Stop execution"
                  >
                    Stop
                  </button>
                )}
                <button
                  onClick={reset}
                  className="rounded-xl border border-[#cfe2d4] px-3 text-[#526158] hover:bg-[#eef6f0]"
                  aria-label="Reset code"
                >
                  <RotateCcw size={16} />
                </button>
              </div>
          </aside>
        </div>
        <div className="bf-footer mt-5 grid gap-4 text-sm text-[#526158] sm:grid-cols-3">
          <div className="rounded-2xl border border-[#dbe9df] bg-white p-4">
            <ShieldCheck size={18} className="text-[#1f7a5c]" />
            <p className="mt-2 font-bold text-[#17211b]">Isolated practice</p>
            <p className="mt-1">
              Practice runs in an isolated runtime; verified submissions use the server judge.
            </p>
          </div>
          <div className="rounded-2xl border border-[#dbe9df] bg-white p-4">
            <Terminal size={18} className="text-[#1f7a5c]" />
            <p className="mt-2 font-bold text-[#17211b]">Useful feedback</p>
            <p className="mt-1">
              See stdout, compile errors, runtime errors and loading progress.
            </p>
          </div>
          <div className="rounded-2xl border border-[#dbe9df] bg-white p-4">
            <ExternalLink size={18} className="text-[#1f7a5c]" />
            <p className="mt-2 font-bold text-[#17211b]">Learn next</p>
            <p className="mt-1">
              <a
                className="font-bold text-[#1f7a5c] hover:underline"
                href="/prepare?area=practice"
              >
                Move from practice to placement preparation →
              </a>
            </p>
          </div>
        </div>
      </main>
      {showShortcuts && (
        <div
          className="fixed inset-0 z-[60] grid place-items-center bg-[#17211b]/40 p-4"
          role="dialog"
          aria-modal="true"
          aria-label="Keyboard shortcuts"
        >
          <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-black">Keyboard shortcuts</h2>
              <button
                onClick={() => setShowShortcuts(false)}
                aria-label="Close shortcuts"
              >
                <X />
              </button>
            </div>
            <div className="mt-5 space-y-3 text-sm">
              <p className="flex justify-between">
                <span>Run code</span>
                <kbd className="rounded bg-[#eef6f0] px-2 py-1 font-mono">
                  Ctrl / ⌘ + Enter
                </kbd>
              </p>
              <p className="flex justify-between">
                <span>Save draft</span>
                <kbd className="rounded bg-[#eef6f0] px-2 py-1 font-mono">
                  Ctrl / ⌘ + S
                </kbd>
              </p>
              <p className="flex justify-between">
                <span>Autocomplete</span>
                <kbd className="rounded bg-[#eef6f0] px-2 py-1 font-mono">
                  Ctrl / ⌘ + Space
                </kbd>
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
