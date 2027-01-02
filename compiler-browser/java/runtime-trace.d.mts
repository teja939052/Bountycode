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

export declare function instrumentSource(language: string, source: string): {
  source: string;
  instrumented: boolean;
  supported: number[];
  unsupported: string[];
};

export declare function instrumentedRuntimeTrace(input: {
  language: string;
  stdout?: string;
  stderr?: string;
  exitCode?: number;
  executionMs?: number;
  truncated?: boolean;
  instrumented?: boolean;
}): {
  trace: ReturnType<typeof terminalRuntimeTrace>;
  stderr: string;
};
