export declare function terminalRuntimeTrace(input: {
  language: string;
  stdout?: string;
  stderr?: string;
  exitCode?: number;
  executionMs?: number;
  truncated?: boolean;
}): {
  version: "bountyforge-runtime-v1";
  evidence: "runtime-trace";
  complete: boolean;
  truncated: boolean;
  events: Array<{
    id: string;
    kind: string;
    label: string;
    evidence: "runtime-trace";
    payload?: Record<string, string | number>;
  }>;
  executionMs: number;
};
