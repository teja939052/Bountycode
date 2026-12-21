import {useEffect, useRef, useState} from "react";
import {browserCompilerEnabled, runBrowserCode, type PracticeResult} from "../../services/browserCompiler";
import {diagnoseObservation} from "../../utils/runtimeEvidence.mjs";
import CodeTracer from "./CodeTracer";
import DiagnosticHints from "./DiagnosticHints";
import "./cresnelReview.css";

/** Unscored transfer only. Never submit this observation to the assessment API. */
export default function NotebookProgram({source, language, illustrativeOutput}:{source:string; language:string; illustrativeOutput?:string}) {
  const [code, setCode] = useState(source);
  const [stdin, setStdin] = useState("");
  const [result, setResult] = useState<PracticeResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [inspect, setInspect] = useState(false);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  const enabled = browserCompilerEnabled(language);
  const diagnostic = result && diagnoseObservation(result, language, code);
  const compareBaseline = result?.success && !result.output_truncated && code === source && stdin === "" && typeof illustrativeOutput === "string";
  const normalize = (value:string) => value.replace(/\r\n/g,"\n").replace(/\n$/,"");

  function invalidate() {
    active.current?.abort();
    active.current = null;
    setBusy(false);
    setResult(null);
    setError("");
    setInspect(false);
  }
  async function run() {
    if (!enabled || active.current || !code.trim()) return;
    const task = new AbortController();
    active.current = task;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const observation = await runBrowserCode(language, code, stdin, task.signal);
      if (!task.signal.aborted) setResult(observation);
    } catch {
      if (!task.signal.aborted) setError("The browser could not run this program. Your edits are still here.");
    } finally {
      if (active.current === task) {
        active.current = null;
        setBusy(false);
      }
    }
  }
  return <section className="cresnel-review min-w-0" aria-label="Transfer notebook">
    <h3>Try a variation · {language === "cpp" ? "C++" : language.toUpperCase()}</h3>
    <p>Change one value. Predict the output before running. This practice does not affect your score.</p>
    <textarea className="cr-code w-full" aria-label="Transfer source" value={code} maxLength={20000}
      rows={Math.min(16, Math.max(5, code.split("\n").length))} spellCheck={false}
      onChange={e => { invalidate(); setCode(e.target.value); }}/>
    <label>Standard input
      <textarea className="block w-full rounded border bg-white p-2 font-mono" rows={2} value={stdin}
        maxLength={8192} onChange={e => { invalidate(); setStdin(e.target.value); }}/>
    </label>
    <div className="flex flex-wrap gap-2">
      {busy ? <button type="button" onClick={invalidate}>Stop</button> :
        <button type="button" disabled={!enabled || !code.trim()} onClick={run}>Run in browser</button>}
      <button type="button" onClick={() => { invalidate(); setCode(source); setStdin(""); }}>Reset program</button>
      <button type="button" disabled={!code.trim()} aria-expanded={inspect} onClick={() => setInspect(!inspect)}>
        {inspect ? "Hide trace tools" : "Open trace tools"}
      </button>
    </div>
    {!enabled && <p>Browser execution is unavailable here. You can still inspect the source structure.</p>}
    <div role="status">
      {busy && "Preparing and running your program…"}
      {error}
      {result && <>
        <strong>{result.success ? "Browser output" : "Run failed"}</strong>
        <pre className="cr-code">{[result.compile_error,result.stderr,result.stdout].filter(Boolean).join("\n") || "No output"}</pre>
        {result.output_truncated && <p>Output was truncated.</p>}
        {compareBaseline && <p>{normalize(result.stdout ?? "") === normalize(illustrativeOutput!) ? "Browser output matches the authored example." : "Browser output differs from the authored example; review the implementation and runtime."} This is formative feedback, not a trusted grade.</p>}
        {diagnostic && <><p>{diagnostic.line && "Line " + diagnostic.line + " · "}{diagnostic.hint}</p>
          <DiagnosticHints kind={diagnostic.kind}/></>}
      </>}
    </div>
    {inspect && <CodeTracer code={code} language={language} stdin={stdin}/>}
  </section>;
}
