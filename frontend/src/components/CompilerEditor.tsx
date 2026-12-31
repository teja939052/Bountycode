import Editor, { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";
import EditorWorker from "../../node_modules/monaco-editor/esm/vs/editor/common/services/editorWebWorkerMain.js?worker";

// Use locally bundled editor assets and a same-origin worker.
self.MonacoEnvironment = { getWorker: () => new EditorWorker() };
loader.config({ monaco });

export function CompilerEditor({ language, theme, value, onChange }: {
  language: string; theme: string; value: string; onChange: (value: string) => void;
}) {
  return <Editor height="100%" language={language === "c" ? "cpp" : language} theme={theme} value={value}
    onChange={(next) => onChange(next ?? "")}
    options={{ ariaLabel: "Source code", automaticLayout: true, minimap: { enabled: false }, fontSize: 14,
      tabSize: 4, wordWrap: "on", scrollBeyondLastLine: false, quickSuggestions: true, suggestOnTriggerCharacters: true }} />;
}
