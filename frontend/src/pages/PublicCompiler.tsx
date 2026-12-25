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
  canBackgroundCompile,
  warmQuickPractice,
} from "../services/browserCompiler";
import { usePythonWarmup } from "../hooks/usePythonWarmup";
import {
  browserCompilerEnabled,
  isStandaloneProgram,
  prepareBrowserRuntime,
  precompileBrowserCode,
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

// Skip the Quick handshake for clearly unsupported syntax. This also lets
// the existing device-aware warmup start while the student is still editing.
// Only the isolated compiler decides whether other programs are supported.
function needsFullCompiler(language: LanguageId, source: string) {
  if (source.length > 8192 || /[^\t\n\r -~]/.test(source)) return true;
  if (language === "python") {
    return (
      /^[ \t]*(?:import|from|for|def|class|while|if|try|with|async)\b/m.test(
        source,
      ) ||
      /^[ \t]*print\s*\(\s*(?:sum|range|len|list|min|max)\s*\(/m.test(source)
    );
  }
  if (
    language !== "java" &&
    /^[ \t]*#[ \t]*(?:define|pragma|include[ \t]*["<](?!(?:stdio\.h|iostream|vector|algorithm)>))/m.test(
      source,
    )
  )
    return true;
  const tokens = source.replace(/"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'/g, "");
  return (
    /\b(?:if|while|switch)\s*\(/.test(tokens) ||
    (language === "cpp"
      ? /\bfor\s*\([^);]*;/.test(tokens)
      : /\bfor\s*\(/.test(tokens))
  );
}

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
function isMeteredConnection() {
  const connection = (
    navigator as Navigator & {
      connection?: { saveData?: boolean; effectiveType?: string };
    }
  ).connection;
  return (
    connection?.saveData === true ||
    ["slow-2g", "2g", "3g"].includes(connection?.effectiveType ?? "")
  );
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
  const quickAvailable =
    import.meta.env.VITE_BOUNTYFORGE_QUICK === "true" &&
    browserCompilerEnabled(language);
  const [fullOnly, setFullOnly] = useState(false);
  const quick =
    quickAvailable && !fullOnly && !needsFullCompiler(language, code);
  const [lastEngine, setLastEngine] = useState("");
  useEffect(() => {
    if (quick && !examplesPage) return warmQuickPractice();
  }, [quick, examplesPage]);
  usePythonWarmup(examplesPage || quick ? "" : language, code);
  const [stdin, setStdin] = useState(() =>
    code === meta.starter && (language === "c" || language === "java")
      ? "41"
      : "",
  );
  const [output, setOutput] = useState("");
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [prepareMessage, setPrepareMessage] = useState("");
  const javaRuntimeConfigured =
    language === "java" &&
    import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS === "true" &&
    import.meta.env.VITE_BROWSER_JAVA_PREWARM === "true";
  // Java can still use Quick mode for the starter, but its full runtime is
  // large enough that waiting for the first complex edit is unacceptable.
  // Start installing it as soon as the visible compiler page opens.
  const allowPrepare = javaRuntimeConfigured;
  const [progress, setProgress] = useState<RuntimeProgress | null>(null);
  const [phase, setPhase] = useState<RuntimePhase>("connecting");
  const [runtimeMetrics, setRuntimeMetrics] = useState<RuntimeMetrics | null>(
    null,
  );
  const [runtimeProfile, setRuntimeProfile] = useState<RuntimeProfile | null>(
    null,
  );
  const [visualOpen, setVisualOpen] = useState(false);
  const [visualizing, setVisualizing] = useState(false);
  const [visualTrace, setVisualTrace] = useState<CompilerVisualTrace | null>(
    null,
  );
  const [visualFrameIndex, setVisualFrameIndex] = useState(0);
  const [visualPlaying, setVisualPlaying] = useState(false);
  const [runtimeVisualTrace, setRuntimeVisualTrace] = useState<BrowserVisualRuntimeTrace | null>(null);
  const [runtimeVisualEventIndex, setRuntimeVisualEventIndex] = useState(0);
  const [runtimeVisualPlaying, setRuntimeVisualPlaying] = useState(false);
  const [runtimeTraceLoading, setRuntimeTraceLoading] = useState(false);
  const [runtimeTraceError, setRuntimeTraceError] = useState("");
  const [fullscreen, setFullscreen] = useState(false);
  const [showShortcuts, setShowShortcuts] = useState(false);
  const [editor, setEditor] = useState<any>(null);
  const abortRef = useRef<AbortController | null>(null);
  const browserRunAbortRef = useRef<AbortController | null>(null);
  const runtimePrepareRef = useRef<AbortController | null>(null);
  const javaPrepareRef = useRef<AbortController | null>(null);
  const precompileRef = useRef<AbortController | null>(null);
  const javaSpeculativeRef = useRef<AbortController | null>(null);
  const visualControllerRef = useRef<AbortController | null>(null);
  const runtimeTraceControllerRef = useRef<AbortController | null>(null);
  const precompileTimerRef = useRef<number | undefined>(undefined);
  const fileInput = useRef<HTMLInputElement>(null);
  const workspaceRef = useRef<HTMLDivElement>(null);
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
  const [runtimeReadyLanguage, setRuntimeReadyLanguage] =
    useState<LanguageId | null>(null);

  const updateCode = (value: string) => {
    if (value !== latestDraft.current)
      precompileRef.current?.abort("draft-edited");
    latestDraft.current = value;
    setCode(value);
    setRuntimeVisualTrace(null);
    setRuntimeVisualEventIndex(0);
    setRuntimeVisualPlaying(false);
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
      javaPrepareRef.current?.abort();
      precompileRef.current?.abort();
      javaSpeculativeRef.current?.abort();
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
    return () => controller.abort();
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
    }, 800); // 1.5x playback: 1200ms base / 1.5
    return () => window.clearInterval(timer);
  }, [visualPlaying, visualTrace]);
  useEffect(() => {
    if (!runtimeVisualPlaying || !runtimeVisualTrace?.events.length) return;
    const timer = window.setInterval(() => {
      setRuntimeVisualEventIndex((current) => {
        if (current >= runtimeVisualTrace.events.length - 1) {
          setRuntimeVisualPlaying(false);
          return current;
        }
        return current + 1;
      });
    }, 667); // Runtime evidence playback uses the same 1.5x teaching rhythm.
    return () => window.clearInterval(timer);
  }, [runtimeVisualPlaying, runtimeVisualTrace]);
  // Keep runtime preparation alive while the student edits. The immutable
  // compiler assets are much more expensive to load than a draft compile.
  useEffect(() => {
    runtimePrepareRef.current?.abort();
    runtimePrepareRef.current = null;
    setRuntimeReadyLanguage(null);
    setPrepareMessage("");
    setPreparing(false);
    // Prepare Full only during an idle-friendly background window. On a slow
    // device, Quick and typing stay ahead of compiler installation; signed-in
    // non-Quick runs can use the server fallback instead of starting a large
    // local download on the critical path.
    const backgroundAllowed = canBackgroundCompile();
    const protectQuick = quick && !backgroundAllowed;
    const canAutoPrepare =
      backgroundAllowed &&
      !protectQuick &&
      (language === "c" ||
        language === "cpp" ||
        language === "python" ||
        (language === "java" && javaRuntimeConfigured));
    if (!canAutoPrepare || !browserCompilerEnabled(language)) return;
    // Keep this preparation alive when source changes from Quick-compatible
    // syntax to a complex program. It is the same visible compiler page and
    // the retained frame is exactly what the full Run needs.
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
            setPrepareMessage(`${meta.name} runtime ready.`);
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
  }, [language, meta.name, quick]);

  // Compile a draft only after the runtime is ready. A code edit now cancels
  // just this short compile and retains the prepared runtime frame.
  useEffect(() => {
    precompileRef.current?.abort();
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    precompileRef.current = null;
    // Keep Quick mode isolated from speculative full compiler work. Full
    // draft precompilation is valuable for complex code, but competing with a
    // Quick run on a constrained device makes the fast path less predictable.
    if (
      abortRef.current ||
      preparing ||
      quick ||
      (language !== "c" && language !== "cpp") ||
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
      void precompileBrowserCode(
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
      )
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
        });
    }, 1200);
    precompileTimerRef.current = timer;
    return () => {
      window.clearTimeout(timer);
      if (precompileTimerRef.current === timer)
        precompileTimerRef.current = undefined;
      controller.abort();
    };
  }, [code, language, preparing, quick, runtimeReadyLanguage]);
  // Java's split runtime already retains a verified class cache. Once the
  // user pauses on a complex draft, use that existing isolated runtime to
  // compile and execute the exact draft speculatively. A matching Run then
  // becomes a class-cache hit instead of paying javac plus VM startup after
  // the click. This is practice-only and never feeds official grading.
  useEffect(() => {
    javaSpeculativeRef.current?.abort();
    javaSpeculativeRef.current = null;
    if (
      language !== "java" ||
      quick ||
      preparing ||
      running ||
      !browserCompilerEnabled("java") ||
      !isStandaloneProgram("java", code) ||
      code.length > 120000 ||
      stdin.length > 50000
    )
      return;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      if (
        controller.signal.aborted ||
        abortRef.current ||
        runtimePrepareRef.current
      )
        return;
      javaSpeculativeRef.current = controller;
      void runBrowserCode(
        "java",
        code,
        stdin,
        controller.signal,
        undefined,
        undefined,
        undefined,
        undefined,
        false,
      )
        .catch(() => {})
        .finally(() => {
          if (javaSpeculativeRef.current === controller)
            javaSpeculativeRef.current = null;
        });
    }, 1200);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [code, stdin, language, quick, preparing, running]);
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
  const activeRuntimeEvent = runtimeVisualTrace?.events[runtimeVisualEventIndex] ?? null;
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
        setRuntimeVisualEventIndex(0);
        setRuntimeVisualPlaying(false);
        void recordBountyForgeEvidence({
          runId: `runtime-${compilerVisualCodeHash(code)}`,
          language,
          engine: "quick",
          evidence: trace.evidence,
          eventCount: trace.events.length,
          complete: trace.complete,
          truncated: trace.truncated,
          executionMs: trace.executionMs,
        });
      }
    } catch (error) {
      if (!controller.signal.aborted) setRuntimeTraceError(error instanceof Error ? error.message : "Runtime visual evidence is unavailable for this draft.");
    } finally {
      if (runtimeTraceControllerRef.current === controller) {
        runtimeTraceControllerRef.current = null;
        setRuntimeTraceLoading(false);
      }
    }
  };
  const prepare = async () => {
    if (!allowPrepare || running || preparing || runtimePrepareRef.current)
      return;
    const executionId = ++executionRef.current;
    javaPrepareRef.current?.abort();
    const controller = new AbortController();
    javaPrepareRef.current = controller;
    setPreparing(true);
    setPrepareMessage("Preparing Java locally. You can keep editing.");
    try {
      await prepareBrowserRuntime(
        "java",
        controller.signal,
        ({ loaded, total }) => {
          if (executionId === executionRef.current && total)
            setProgress({ loaded, total });
        },
      );
      if (executionId === executionRef.current)
        setPrepareMessage("Java runtime preparation complete. Run when ready.");
    } catch {
      if (executionId === executionRef.current)
        setPrepareMessage("Preparation did not finish. Run code to retry.");
    } finally {
      if (javaPrepareRef.current === controller) javaPrepareRef.current = null;
      if (executionId === executionRef.current) {
        setPreparing(false);
        setProgress(null);
      }
    }
  };
  const run = async () => {
    // React state is committed asynchronously; the controller is the
    // synchronous single-flight guard for both clicks and keyboard shortcuts.
    if (abortRef.current) return;
    if (precompileTimerRef.current !== undefined) {
      clearTimeout(precompileTimerRef.current);
      precompileTimerRef.current = undefined;
      precompileRef.current?.abort();
      precompileRef.current = null;
    }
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
    setOutput("");
    setError("");
    setProgress(null);
    setRuntimeMetrics(null);
    setRuntimeProfile(null);
    setPhase("connecting");
    try {
      setLastEngine("");
      const useServerFirst = !quick && hasServerCompilerSession();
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
          quick,
        );
      const runServerFallback = async () => {
        browserController.abort();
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
          if (controller.signal.aborted) throw error;
          result = await startBrowserRun();
        }
      } else {
        result = await startBrowserRun();
      }
      if (controller.signal.aborted || executionId !== executionRef.current)
        return;
      setLastEngine(
        result.engine === "server"
          ? "Server compiler"
          : result.engine === "quick"
            ? "Quick mode"
            : "Full compiler",
      );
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
          engine:
            result.engine === "server"
              ? "server"
              : result.engine === "quick"
                ? "quick"
                : "full",
          duration_ms: performance.now() - runStarted,
          lesson_path: location.pathname,
          success: result.success,
          quick_candidate: quick,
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
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    abortRef.current?.abort();
    abortRef.current = null;
    browserRunAbortRef.current?.abort();
    browserRunAbortRef.current = null;
    runtimePrepareRef.current?.abort();
    runtimePrepareRef.current = null;
    javaPrepareRef.current?.abort();
    javaPrepareRef.current = null;
    precompileRef.current?.abort();
    precompileRef.current = null;
    javaSpeculativeRef.current?.abort();
    javaSpeculativeRef.current = null;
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
    setStdin(language === "c" || language === "java" ? "41" : "");
    setLastEngine("");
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
  }, [code, stdin, running, preparing, storageKey, quick]);

  return (
    <div className="min-h-screen bg-[#f7faf7] text-[#17211b]">
      {allowPrepare && isMeteredConnection() && (
        <p
          role="status"
          className="mx-auto max-w-7xl px-4 py-2 text-xs font-semibold text-[#8a5a22]"
        >
          Java’s browser runtime is about 31 MB. On metered data, signed-in runs
          use the server if local preparation exceeds 1.5 seconds.
        </p>
      )}
      {(language === "c" || language === "cpp") && prepareMessage && (
        <p
          role="status"
          className="mx-auto max-w-7xl px-4 py-2 text-sm font-semibold text-[#1f7a5c]"
        >
          {prepareMessage} {running && "Your run will start automatically."}
        </p>
      )}
      {error && !running && (
        <div className="mx-auto mt-4 max-w-7xl rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          Browser practice failed. Your source and input remain on this device.
          Server fallback is disabled for guest compiler sessions until its
          authentication and isolation guarantees are certified.
        </div>
      )}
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
              .map(([name, ms]) => `${name} ${ms}ms`)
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
      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:py-12">
        {quickAvailable && (
          <div className="mb-5 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-[#cfe2d4] bg-white px-4 py-3 text-sm text-[#36584c]">
            <label className="flex items-center gap-2 font-semibold">
              <input
                type="checkbox"
                checked={fullOnly}
                disabled={running}
                onChange={(e) => setFullOnly(e.target.checked)}
              />
              Always use full compiler
            </label>
            <span className="flex-1 basis-72">
              {quick
                ? "Quick mode runs basic integer and output programs. Other code loads the full compiler automatically."
                : "Full language tools run on this device. The first download may take a while."}
            </span>
            <span role="status" className="font-bold">
              {running
                ? quick && phase === "connecting"
                  ? "Checking quick mode…"
                  : "Using full compiler…"
                : lastEngine && "Last run · " + lastEngine}
            </span>
          </div>
        )}
        <div className="mb-8 flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.24em] text-[#1f7a5c]">
              Powered by BountyForge
            </p>
            <h1 className="max-w-3xl text-4xl font-black tracking-tight sm:text-5xl">
              {hasLanguage ? meta.name : "Free"} online compiler
            </h1>
            <p className="mt-3 max-w-2xl text-base leading-7 text-[#5f6e65]">
              Write, compile and execute {meta.name} directly in your browser.
              Your draft stays on this device; official assessment grading
              remains server-verified.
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
          className="mb-5 flex flex-wrap gap-2"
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
        <section
          ref={workspaceRef}
          className={`overflow-hidden rounded-3xl border border-[#cfe2d4] bg-white shadow-[0_24px_70px_rgba(30,79,54,0.12)] ${fullscreen ? "fixed inset-3 z-50 flex flex-col" : ""}`}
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
              <span className="text-xs text-[#718077]">Local practice</span>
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
              <button
                onClick={() => setFullscreen((v) => !v)}
                className="rounded-lg p-1.5 text-[#526158] hover:bg-[#eef6f0]"
                aria-label="Toggle fullscreen"
              >
                {fullscreen ? <Square size={16} /> : <Fullscreen size={16} />}
              </button>
            </div>
          </div>
          <div
            className={`grid min-h-[560px] ${fullscreen ? "flex-1 lg:grid-cols-[1fr_360px]" : "lg:grid-cols-[1fr_360px]"}`}
          >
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
                      theme="vs"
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
            <aside className="flex flex-col bg-white">
              <div className="border-b border-[#e3ece5] p-4">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="compiler-stdin"
                    className="flex items-center gap-2 text-sm font-bold"
                  >
                    <Terminal size={16} className="text-[#1f7a5c]" /> Standard
                    input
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
                  placeholder="Input sent to your program…"
                  className="mt-3 min-h-24 w-full resize-y rounded-xl border border-[#dbe9df] bg-[#fbfdfb] p-3 font-mono text-sm outline-none focus:border-[#1f7a5c]"
                />
              </div>
              <div className="flex items-center justify-between border-b border-[#e3ece5] p-4">
                <span className="text-sm font-bold">Output</span>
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
              <div>
                {allowPrepare && (
                  <div className="border-t border-[#e3ece5] px-4 py-2">
                    <button
                      type="button"
                      onClick={prepare}
                      disabled={running || preparing}
                      className="text-xs font-bold text-[#1f7a5c] disabled:opacity-50"
                    >
                      {preparing
                        ? "Preparing Java…"
                        : "Prepare Java while editing"}
                    </button>
                    <p role="status" className="text-xs text-[#526158]">
                      {prepareMessage}
                    </p>
                  </div>
                )}
              </div>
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
        </section>
        {visualOpen && (
          <section
            className="mt-5 overflow-hidden rounded-3xl border border-[#cfe2d4] bg-white shadow-sm"
            aria-label="BountyForge visual lens"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e3ece5] bg-[#fbfdfb] px-5 py-4">
              <div>
                <p className="flex items-center gap-2 text-xs font-black uppercase tracking-[0.2em] text-[#1f7a5c]"><Sparkles size={14} /> BountyForge</p>
                <h2 className="mt-1 text-xl font-black">Understand what this draft is doing</h2>
              </div>
              <div className="flex items-center gap-2">
                <span className="rounded-full border border-[#d6a553]/40 bg-[#fff8e8] px-3 py-1 text-[11px] font-bold text-[#8a5a22]">Static code lens</span>
                <button type="button" onClick={() => setVisualOpen(false)} className="rounded-lg p-1.5 text-[#526158] hover:bg-[#eef6f0]" aria-label="Close BountyForge visual lens"><X size={17} /></button>
              </div>
            </div>
            <div className="border-b border-[#e3ece5] bg-[#f7faf7] px-5 py-3 text-sm text-[#526158]">
              Run stays independent and fast. This lens is deterministic, bounded and advisory; it does not replace execution, hidden tests or server-authoritative grading.
            </div>
            <div className="flex flex-wrap items-center gap-3 border-b border-[#e3ece5] px-5 py-3">
              <button type="button" onClick={() => void captureRuntimeTrace()} disabled={runtimeTraceLoading || !quickAvailable} className="inline-flex items-center gap-2 rounded-lg border border-[#1f7a5c] px-3 py-2 text-xs font-bold text-[#1f7a5c] hover:bg-[#e7f4ea] disabled:cursor-not-allowed disabled:opacity-50">{runtimeTraceLoading ? "Capturing runtime evidence…" : "Capture actual runtime trace"}</button>
              <span className="text-xs text-[#718077]">Available for the bounded Quick language subset; complex drafts remain static-analysis only.</span>
              {runtimeTraceError && <span role="alert" className="text-xs font-semibold text-[#a33a2b]">{runtimeTraceError}</span>}
            </div>
            {visualizing && <div className="px-5 py-8 text-sm font-semibold text-[#526158]" role="status">Building a visual replay off the execution path…</div>}
            {!visualizing && visualTrace && activeVisualFrame && (
              <div className="grid gap-5 p-5 lg:grid-cols-[1.1fr_0.9fr]">
                <div>
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#718077]">Execution lens · {visualTrace.frames.length} bounded frames</p>
                      <h3 className="mt-1 text-lg font-black">{activeVisualFrame.title}</h3>
                    </div>
                    <span className={`rounded-full px-3 py-1 text-[11px] font-bold ${activeVisualFrame.kind === "error" ? "bg-[#fff0ed] text-[#a33a2b]" : "bg-[#e7f4ea] text-[#1f7a5c]"}`}>{activeVisualFrame.kind}</span>
                  </div>
                  <p className="mt-2 text-sm leading-6 text-[#526158]">{activeVisualFrame.detail}</p>
                  <div className="mt-4 flex items-center gap-2" aria-label="Execution Cinema controls">
                    <button type="button" onClick={() => { setVisualPlaying(false); setVisualFrameIndex((index) => Math.max(0, index - 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Previous visual frame"><ChevronLeft size={15} /></button>
                    <button type="button" onClick={() => setVisualPlaying((playing) => !playing)} className="inline-flex items-center gap-2 rounded-lg bg-[#1f7a5c] px-3 py-2 text-xs font-bold text-white hover:bg-[#185d46]" aria-label={visualPlaying ? "Pause visual replay" : "Play visual replay"}>{visualPlaying ? <Pause size={14} /> : <Play size={14} />} {visualPlaying ? "Pause" : "Play"} · 1.5×</button>
                    <button type="button" onClick={() => { setVisualPlaying(false); setVisualFrameIndex((index) => Math.min(visualTrace.frames.length - 1, index + 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Next visual frame"><ChevronRight size={15} /></button>
                    <span className="text-xs text-[#718077]">Frame {visualFrameIndex + 1} / {visualTrace.frames.length}</span>
                  </div>
                  {activeVisualFrame.line && <p className="mt-2 font-mono text-xs text-[#718077]">Source line {activeVisualFrame.line}</p>}
                  {visualTrace.diagnostics.length > 0 && <div className="mt-4 rounded-2xl border border-[#f1d5a4] bg-[#fffaf0] p-3 text-sm text-[#8a5a22]"><strong>Why this matters:</strong> {visualTrace.diagnostics.join(" ")}</div>}
                  {visualTrace.suggestion && <div className="mt-4 rounded-2xl border border-[#cfe2d4] bg-[#f7faf7] p-3"><p className="text-sm font-bold">{visualTrace.suggestion.title}</p><p className="mt-1 text-xs leading-5 text-[#526158]">{visualTrace.suggestion.detail} Applying it changes only your local draft.</p><button type="button" onClick={() => { updateCode(visualTrace.suggestion!.code); setVisualFrameIndex(0); }} className="mt-3 rounded-lg bg-[#1f7a5c] px-3 py-2 text-xs font-bold text-white hover:bg-[#185d46]">Apply correction and replay</button></div>}
                  <div className="mt-5 flex flex-wrap gap-2" aria-label="Visual replay frames">
                    {visualTrace.frames.map((item, index) => <button key={item.id} type="button" onClick={() => setVisualFrameIndex(index)} className={`rounded-full border px-3 py-1.5 text-xs font-bold ${index === visualFrameIndex ? "border-[#1f7a5c] bg-[#1f7a5c] text-white" : "border-[#dbe9df] text-[#526158] hover:border-[#1f7a5c]"}`}>{index + 1}. {item.title}</button>)}
                  </div>
                  <div className="mt-5 rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4">
                    <p className="text-xs font-black uppercase tracking-[0.18em] text-[#718077]">AST Explorer · source map</p>
                    <p className="mt-1 text-xs text-[#718077]">A bounded syntax map, not a claim of full language parsing.</p>
                    <div className="mt-3 flex flex-wrap gap-2">{visualTrace.syntaxNodes.map((node) => <button key={node.id} type="button" onClick={() => { const frameIndex = visualTrace.frames.findIndex((item) => item.line === node.line); if (frameIndex >= 0) setVisualFrameIndex(frameIndex); }} className="rounded-lg border border-[#dbe9df] bg-white px-2.5 py-1.5 text-left text-xs hover:border-[#1f7a5c]"><span className="font-bold text-[#1f7a5c]">{node.kind}</span><span className="ml-1 text-[#526158]">L{node.line}</span><span className="ml-1 text-[#718077]">{node.label}</span></button>)}</div>
                  </div>
                </div>
                <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4">
                  <p className="text-xs font-black uppercase tracking-[0.18em] text-[#718077]">Memory landscape</p>
                  {activeVisualFrame.array ? <div className="mt-4 flex flex-wrap gap-2">{activeVisualFrame.array.values.map((value, index) => <div key={`${index}-${value}`} className={`min-w-14 rounded-xl border p-2 text-center ${activeVisualFrame.array?.activeIndex === index ? "border-[#d6a553] bg-[#fff8e8]" : "border-[#dbe9df] bg-white"}`}><div className="font-mono text-xs text-[#718077]">[{index}]</div><div className="mt-1 font-mono font-black">{value}</div></div>)}</div> : <p className="mt-4 rounded-xl border border-dashed border-[#dbe9df] p-5 text-sm text-[#718077]">No memory structure is supported by this lens yet.</p>}
                  {visualTrace.causalChain.length > 0 && <div className="mt-5 border-t border-[#e3ece5] pt-4"><p className="text-xs font-black uppercase tracking-[0.18em] text-[#718077]">Causal error chain</p><div className="mt-3 space-y-3">{visualTrace.causalChain.map((cause, index) => <button key={cause.id} type="button" onClick={() => { const frameIndex = visualTrace.frames.findIndex((item) => item.line === cause.line); if (frameIndex >= 0) setVisualFrameIndex(frameIndex); }} className="block w-full rounded-xl border border-[#f1d5a4] bg-[#fffaf0] p-3 text-left"><span className="text-[11px] font-black text-[#8a5a22]">{index + 1}. {cause.title}</span><span className="mt-1 block text-xs leading-5 text-[#526158]">{cause.detail}</span>{cause.line && <span className="mt-1 block font-mono text-[10px] text-[#718077]">Source line {cause.line} · {cause.evidence}</span>}</button>)}</div></div>}
                  <div className="mt-5 border-t border-[#e3ece5] pt-4"><p className="text-xs font-bold uppercase tracking-[0.18em] text-[#718077]">Evidence</p><p className="mt-1 text-sm font-bold text-[#1f7a5c]">{visualTrace.evidence}</p><p className="mt-1 text-xs text-[#718077]">Draft hash {visualTrace.codeHash} · no AI call · no grading state changed</p></div>
                  {runtimeVisualTrace && activeRuntimeEvent && <div className="mt-5 border-t border-[#e3ece5] pt-4">
                    <p className="text-xs font-black uppercase tracking-[0.18em] text-[#1f7a5c]">Actual runtime evidence</p>
                    <p className="mt-1 text-xs text-[#526158]">{runtimeVisualTrace.events.length} bounded events · {runtimeVisualTrace.executionMs.toFixed(1)} ms · {runtimeVisualTrace.complete ? "complete" : "truncated"}</p>
                    <div className="mt-3 rounded-xl border border-[#cfe2d4] bg-white p-3" aria-live="polite">
                      <div className="flex items-center justify-between gap-3"><span className="text-[11px] font-black uppercase tracking-[0.16em] text-[#1f7a5c]">Step {runtimeVisualEventIndex + 1} / {runtimeVisualTrace.events.length}</span><span className="rounded-full bg-[#e7f4ea] px-2 py-1 text-[10px] font-bold text-[#1f7a5c]">{activeRuntimeEvent.kind}</span></div>
                      <p className="mt-2 text-sm font-bold text-[#17211b]">{activeRuntimeEvent.label}</p>
                      {activeRuntimeEvent.payload && <p className="mt-1 break-words font-mono text-xs text-[#718077]">{Object.entries(activeRuntimeEvent.payload).map(([key, value]) => `${key}=${value}`).join(" ")}</p>}
                    </div>
                    <div className="mt-3 flex items-center gap-2" aria-label="Runtime evidence playback controls">
                      <button type="button" onClick={() => { setRuntimeVisualPlaying(false); setRuntimeVisualEventIndex((index) => Math.max(0, index - 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Previous runtime event"><ChevronLeft size={15} /></button>
                      <button type="button" onClick={() => setRuntimeVisualPlaying((playing) => !playing)} className="inline-flex items-center gap-2 rounded-lg bg-[#1f7a5c] px-3 py-2 text-xs font-bold text-white hover:bg-[#185d46]" aria-label={runtimeVisualPlaying ? "Pause runtime evidence" : "Play runtime evidence"}>{runtimeVisualPlaying ? <Pause size={14} /> : <Play size={14} />} {runtimeVisualPlaying ? "Pause" : "Play"} · 1.5×</button>
                      <button type="button" onClick={() => { setRuntimeVisualPlaying(false); setRuntimeVisualEventIndex((index) => Math.min(runtimeVisualTrace.events.length - 1, index + 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Next runtime event"><ChevronRight size={15} /></button>
                    </div>
                    <input type="range" min="0" max={Math.max(0, runtimeVisualTrace.events.length - 1)} value={runtimeVisualEventIndex} onChange={(event) => { setRuntimeVisualPlaying(false); setRuntimeVisualEventIndex(Number(event.target.value)); }} className="mt-3 w-full accent-[#1f7a5c]" aria-label="Runtime evidence timeline" />
                    <div className="mt-3 flex max-h-40 flex-wrap gap-2 overflow-y-auto" aria-label="Runtime evidence steps">{runtimeVisualTrace.events.slice(0, 64).map((item, index) => <button key={item.id} type="button" onClick={() => { setRuntimeVisualPlaying(false); setRuntimeVisualEventIndex(index); }} className={`rounded-full border px-2.5 py-1 text-[11px] font-bold ${index === runtimeVisualEventIndex ? "border-[#1f7a5c] bg-[#1f7a5c] text-white" : "border-[#dbe9df] text-[#526158] hover:border-[#1f7a5c]"}`}>{index + 1}. {item.kind}</button>)}</div>
                  </div>}
                </div>
              </div>
            )}
          </section>
        )}
        <div className="mt-5 grid gap-4 text-sm text-[#526158] sm:grid-cols-3">
          <div className="rounded-2xl border border-[#dbe9df] bg-white p-4">
            <ShieldCheck size={18} className="text-[#1f7a5c]" />
            <p className="mt-2 font-bold text-[#17211b]">Isolated practice</p>
            <p className="mt-1">
              Execution runs in a browser worker on a separate runtime origin.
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
