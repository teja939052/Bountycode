import Editor, { loader } from "@monaco-editor/react";
import { useEffect } from "react";
import * as monaco from "monaco-editor";
import EditorWorker from "../../node_modules/monaco-editor/esm/vs/editor/common/services/editorWebWorkerMain.js?worker";

// Use locally bundled editor assets and a same-origin worker.
self.MonacoEnvironment = { getWorker: () => new EditorWorker() };
loader.config({ monaco });
monaco.editor.defineTheme("bounty-red", {
  base: "vs-dark", inherit: true,
  rules: [
    { token: "keyword", foreground: "ff737d" },
    { token: "string", foreground: "e8bf83" },
    { token: "comment", foreground: "a39a9f", fontStyle: "italic" },
    { token: "number", foreground: "f5a3a8" },
  ],
  colors: { "editor.background": "#1c1518", "editor.foreground": "#f4e8e9", "editorCursor.foreground": "#ff6573", "editor.lineHighlightBackground": "#302126", "editor.selectionBackground": "#84394288" },
});

const snippets: Record<string, { label: string; detail: string; body: string }[]> = {
  c: [
    { label: "printf", detail: "Print formatted output", body: 'printf("${1:%d}\\n", ${2:value});' },
    { label: "for", detail: "Counted loop", body: "for (int ${1:i} = 0; $1 < ${2:n}; $1++) {\n\t$0\n}" },
  ],
  cpp: [
    { label: "cout", detail: "Print to standard output", body: "std::cout << ${1:value} << '\\n';" },
    { label: "for", detail: "Counted loop", body: "for (int ${1:i} = 0; $1 < ${2:n}; ++$1) {\n\t$0\n}" },
  ],
  python: [
    { label: "print", detail: "Print a value", body: "print(${1:value})" },
    { label: "for", detail: "Loop over a range", body: "for ${1:i} in range(${2:n}):\n\t$0" },
    { label: "def", detail: "Define a function", body: "def ${1:name}(${2:args}):\n\t$0" },
  ],
  java: [
    { label: "sout", detail: "Print a line", body: "System.out.println(${1:value});" },
    { label: "for", detail: "Counted loop", body: "for (int ${1:i} = 0; $1 < ${2:n}; $1++) {\n\t$0\n}" },
  ],
};

export function CompilerEditor({ language, theme, value, onChange }: {
  language: string; theme: string; value: string; onChange: (value: string) => void;
}) {
  useEffect(() => {
    const provider = monaco.languages.registerCompletionItemProvider(language === "c" ? "cpp" : language, {
      provideCompletionItems(model, position) {
        const word = model.getWordUntilPosition(position);
        const range = { startLineNumber: position.lineNumber, endLineNumber: position.lineNumber, startColumn: word.startColumn, endColumn: word.endColumn };
        return { suggestions: (snippets[language] ?? []).map((snippet) => ({
          label: snippet.label, detail: snippet.detail, kind: monaco.languages.CompletionItemKind.Snippet,
          insertText: snippet.body, insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet, range,
        })) };
      },
    });
    return () => provider.dispose();
  }, [language]);
  return <Editor height="100%" language={language === "c" ? "cpp" : language} theme={theme} value={value}
    onChange={(next) => onChange(next ?? "")}
    options={{ ariaLabel: "Source code", automaticLayout: true, minimap: { enabled: false }, fontSize: 14,
      tabSize: 4, wordWrap: "on", scrollBeyondLastLine: false, quickSuggestions: true, suggestOnTriggerCharacters: true }} />;
}
