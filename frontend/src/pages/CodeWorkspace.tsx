import { useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  Code2, Play, Square, RefreshCw, Terminal, Database, Copy, CheckCircle, XCircle
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface CodeWorkspaceProps {
  language?: string;
  starterCode?: string;
  lessonId?: string;
}

export default function CodeWorkspace({
  language = "python",
  starterCode = "",
  lessonId,
}: CodeWorkspaceProps) {
  const [code, setCode] = useState(starterCode);
  const [output, setOutput] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string; error?: string } | null>(null);
  const navigate = useNavigate();

  const handleRun = useCallback(async () => {
    setIsRunning(true);
    setResult(null);
    try {
      const response = await api.compiler.executeCode({
        language,
        code,
      });
      setOutput(response.output || "");
      setResult({ ok: response.success === true, text: response.output || "", error: response.success ? undefined : response.error || "Execution failed" });
    } catch (err: any) {
      setResult({ ok: false, text: "", error: err?.message || "Execution failed" });
    } finally {
      setIsRunning(false);
    }
  }, [code, language]);

  const handleReset = useCallback(() => {
    setCode(starterCode);
    setOutput("");
    setResult(null);
  }, [starterCode]);

  return (
    <Card tone="programming" interactive={false} className="max-w-4xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Code2 size={14} className="text-text-primary" />
            <span className="font-mono text-xs text-text-secondary">{language}</span>
          </div>
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${isRunning ? "bg-emerald-500 animate-pulse" : "bg-text-muted"}`} />
            <span className="text-[10px] text-text-muted">{isRunning ? "Running..." : "Idle"}</span>
          </div>
        </div>
      </div>

      <div className="p-0 flex flex-col h-[600px]">
        {/* Editor */}
        <div className="flex-1 border-b border-border/50 flex flex-col">
          <div className="px-4 py-2 bg-black/20 border-b border-border/50 flex items-center justify-between">
            <span className="text-[10px] font-mono text-text-muted">{language === "python" ? "editor.py" : language === "cpp" ? "editor.cpp" : language === "java" ? "Main.java" : language === "c" ? "editor.c" : "editor"}</span>
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm" onClick={handleRun} disabled={isRunning}>
                {isRunning ? <Square size={12} /> : <Play size={12} />} Run
              </Button>
              <Button variant="ghost" size="sm" onClick={handleReset}>
                <RefreshCw size={12} /> Reset
              </Button>
            </div>
          </div>
          <textarea
            value={code}
            onChange={(e) => setCode(e.target.value)}
            className="w-full h-full font-mono text-sm text-text-primary bg-black p-4 focus:outline-none resize-none"
            placeholder="Write your code here..."
          />
        </div>

        {/* Output */}
        <div className="h-1/3 border-t border-border/50 bg-black/20 flex flex-col">
          <div className="px-4 py-2 border-b border-border/50 flex items-center justify-between">
            <span className="text-[10px] font-mono text-text-muted">Output</span>
            {result && (
              <span className={`text-[10px] font-bold ${result.ok ? "text-emerald-600" : "text-rose-600"}`}>
                {result.ok ? "✓ Success" : "✗ Error"}
              </span>
            )}
          </div>
          <div className="flex-1 p-4 font-mono text-xs overflow-y-auto">
            {result?.error ? (
              <span className="text-rose-500">{result.error}</span>
            ) : (
              <span className="text-text-secondary">{output || "No output yet"}</span>
            )}
          </div>
        </div>
      </div>

      {lessonId && (
        <div className="p-4 border-t border-border/50 bg-surface-elevated/50">
          <div className="flex items-center justify-between">
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate(`/learn/lesson/${lessonId}`)}
            >
                <Code2 size={14} className="mr-2" /> Back to Lesson
              </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                if (result?.ok) {
                  navigate(`/learn/lesson/${lessonId}?step=complete`);
                }
              }}
              disabled={!result?.ok}
            >
              <CheckCircle size={14} className="mr-2" /> Mark Step Complete
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}
