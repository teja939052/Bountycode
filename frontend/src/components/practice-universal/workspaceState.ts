import { parseFunctionContract, supportsFunctionContract } from "../../services/browserFunctionHarness";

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
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? Object.fromEntries(Object.entries(parsed).filter(([key,value])=>Object.prototype.hasOwnProperty.call(LANGUAGE_STARTERS,key)&&typeof value==="string")) as Record<string,string> : {};
  } catch {
    return {};
  }
}

export function functionStarter(language: string, rawContract: unknown): string | null {
  const contract = parseFunctionContract(rawContract);
  if (!contract || !supportsFunctionContract(language,contract)) return null;
  const receiver=contract.receiver??(language==="java"?"solution":"free");
  const boolType=language==="java"?"boolean":"bool";
  const names=contract.parameters.map((type,index)=>type==="int[]"
    ?language==="c"?"int* arg"+(index+1)+", int arg"+(index+1)+"_length":language==="cpp"?"std::vector<int> arg"+(index+1):"int[] arg"+(index+1)
    :(type==="bool"?boolType:"int")+" arg"+(index+1));
  const resultType=contract.returns==="bool"?boolType:contract.returns==="int[]"?(language==="java"?"int[]":"std::vector<int>"):"int";
  const defaultReturn=contract.returns==="bool"?"false":contract.returns==="int[]"?(language==="java"?"new int[0]":"{}"):"0";
  if(language==="python")return "def "+contract.name+"("+contract.parameters.map((_,i)=>"arg"+(i+1)).join(", ")+"):\n    # Implement the function contract.\n    pass\n";
  const signature=resultType+" "+contract.name+"("+names.join(", ")+")";
  const body=signature+" {\n    return "+defaultReturn+";\n}";
  if(language==="c")return "#include <stdbool.h>\n\n"+body+"\n";
  if(language==="cpp"){
    if(receiver==="free")return "#include <vector>\n\n"+body+"\n";
    return "#include <vector>\n\nclass Solution {\npublic:\n    "+(receiver==="static"?"static ":"")+body.replaceAll("\n","\n    ")+"\n};\n";
  }
  return "class Solution {\n    public "+(receiver==="static"?"static ":"")+body.replaceAll("\n","\n    ")+"\n}\n";
}

export function isCurrentExecution(version: number, currentVersion: number) {
  return version === currentVersion;
}

type ExecutionCase = { input: string; expected: string };

/**
 * Stable identity for a local execution request. Results are only valid for
 * the exact source, language, stdin and visible-case snapshot that produced
 * them; hidden cases are never part of this client-side identity.
 */
export function executionInputKey({
  source,
  language,
  stdin = "",
  visibleCases = [],
}: {
  source: string;
  language: string;
  stdin?: string;
  visibleCases?: ReadonlyArray<ExecutionCase>;
}) {
  return JSON.stringify([
    language,
    source,
    stdin,
    visibleCases.map(({ input, expected }) => [input, expected]),
  ]);
}

export type VerifiedSubmissionResult = {
  score: number;
  passed: boolean;
  results: Array<Record<string, unknown>>;
};

/** Normalize server verdicts without ever forwarding hidden test payloads. */
export function normalizeVerifiedSubmission(raw: unknown): VerifiedSubmissionResult {
  const value = raw && typeof raw === "object" ? raw as Record<string, unknown> : {};
  const rawResults = Array.isArray(value.test_results)
    ? value.test_results
    : Array.isArray(value.results) ? value.results : [];
  const results = rawResults.filter(item=>{
    if(!item||typeof item!=="object")return false;
    const r=item as Record<string,unknown>;
    return !r.is_hidden&&!r.isHidden&&!r.hidden;
  }).map((item) => {
    const result = item && typeof item === "object" ? item as Record<string, unknown> : {};
    return {
      passed: Boolean(result.passed ?? result.is_correct ?? false),
      input: result.input,
      expected: result.expected,
      actual: result.actual,
      execution_time: result.execution_time,
    };
  });
  return {
    score: typeof value.score === "number" && Number.isFinite(value.score) ? value.score : 0,
    passed: Boolean(value.passed ?? value.all_passed ?? false),
    results,
  };
}
