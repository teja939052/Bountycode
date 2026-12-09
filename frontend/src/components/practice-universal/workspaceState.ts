import { parseFunctionContract } from "../../services/browserFunctionHarness";

export const LANGUAGE_STARTERS: Record<string, string> = {
  python: 'import sys\n\ndef main():\n    # Read stdin and print your answer.\n    pass\n\nif __name__ == "__main__":\n    main()\n',
  c: '#include <stdio.h>\n\nint main(void) {\n    /* Read stdin and print your answer. */\n    return 0;\n}\n',
  cpp: '#include <iostream>\n\nint main() {\n    // Read stdin and print your answer.\n    return 0;\n}\n',
  java: 'import java.io.*;\n\npublic class Main {\n    public static void main(String[] args) throws Exception {\n        // Read stdin and print your answer.\n    }\n}\n',
};

export function draftKey(userId?: string, questionId?: string) {
  return userId && questionId
    ? `bountycode:draft:${encodeURIComponent(userId)}:${encodeURIComponent(questionId)}`
    : null;
}

export function readDrafts(userId?: string, questionId?: string): Record<string, string> {
  const key = draftKey(userId, questionId);
  if (!key || typeof window === "undefined") return {};
  try {
    const parsed = JSON.parse(window.localStorage.getItem(key) || "{}");
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

export function functionStarter(language: string, rawContract: unknown): string | null {
  const contract = parseFunctionContract(rawContract);
  const boolType = language === "java" ? "boolean" : "bool";
  if (!contract) return null;
  const names = contract.parameters.map((type, index) => type === "int[]"
    ? language === "c" ? `int* arg${index + 1}, int arg${index + 1}_length` : language === "cpp" ? `std::vector<int> arg${index + 1}` : `int[] arg${index + 1}`
    : `${type === "bool" ? boolType : "int"} arg${index + 1}`);
  const defaultReturn = contract.returns === "bool" ? "false" : contract.returns === "int[]" ? "{}" : "0";
  if (language === "python") return `def ${contract.name}(${contract.parameters.map((_, i) => `arg${i + 1}`).join(", ")}):\n    # Implement the function contract.\n    pass\n`;
  if (language === "c") return `#include <stdbool.h>\n\n${contract.returns === "bool" ? "bool" : "int"} ${contract.name}(${names.join(", ")}) {\n    return ${defaultReturn};\n}\n`;
  if (language === "cpp") return `#include <vector>\n\nclass Solution {\npublic:\n    ${contract.returns === "bool" ? "bool" : contract.returns === "int[]" ? "std::vector<int>" : "int"} ${contract.name}(${names.join(", ")}) {\n        return ${defaultReturn};\n    }\n};\n`;
  return `class Solution {\n    public ${contract.returns === "bool" ? "boolean" : contract.returns === "int[]" ? "int[]" : "int"} ${contract.name}(${names.join(", ")}) {\n        return ${defaultReturn};\n    }\n}\n`;
}

export function isCurrentExecution(version: number, currentVersion: number) {
  return version === currentVersion;
}
