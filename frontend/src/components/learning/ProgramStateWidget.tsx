import React, { useState } from 'react';

export type Action = 'step_forward' | 'step_backward' | 'reset';
export type Frame = {
  pc: number; step: number; status: 'running' | 'halted' | 'error';
  variables: Record<string, number | boolean | number[]>;
  output: (number | boolean | number[])[];
  event: { pc: number; op: string; changed: string[]; condition?: boolean; error?: string } | null;
  allowed_actions: Action[];
};
export type Props = {
  frame: Frame;
  // Must send the actual action to the existing authenticated runtime and fetch the authoritative public view.
  onAction: (action: Action) => Promise<void>;
  // Author-provided instruction display, indexed by IR instruction, not an arbitrary source parser.
  instructions: string[];
};

export function ProgramStateWidget({ frame, onAction, instructions }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function act(action: Action) {
    if (busy || !frame.allowed_actions.includes(action)) return;
    setBusy(true); setError('');
    try { await onAction(action); }
    catch { setError('Could not update the simulation. Retry the action.'); }
    finally { setBusy(false); }
  }
  const pointerNames = ['lo', 'mid', 'hi', 'i'];
  return <section aria-label="Program execution laboratory" className="space-y-4 rounded-xl border border-white/15 p-4">
    <header className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-lg font-semibold">Execution laboratory</h2>
      <span role="status">Step {frame.step} · {frame.status}</span>
    </header>
    <div className="grid gap-4 lg:grid-cols-2">
      <ol className="overflow-auto rounded-lg bg-slate-950 p-3 font-mono text-sm text-slate-100">
        {instructions.map((line, i) => <li key={i} aria-current={frame.status==='running' && frame.pc===i ? 'step' : undefined}
          className={`whitespace-pre-wrap rounded px-2 py-1 ${frame.status==='running' && frame.pc===i ? 'bg-sky-900 ring-1 ring-sky-400' : ''}`}>
          <span className="mr-3 text-slate-400">{i+1}</span>{line}
        </li>)}
      </ol>
      <div className="space-y-3" aria-live="polite">
        <h3 className="font-semibold">Live variable state</h3>
        {Object.entries(frame.variables).map(([name,v]) => <div key={name} className={`rounded-lg border p-3 transition-colors motion-reduce:transition-none ${frame.event?.changed.includes(name) ? 'border-sky-400 bg-sky-500/10' : 'border-white/15'}`}>
          <div className="mb-2 font-mono text-sm">{name}</div>
          {Array.isArray(v) ? <div className="flex flex-wrap gap-2">{v.map((n,i) => <div key={i} className="min-w-10 text-center">
            <div className="min-h-5 text-xs">{pointerNames.filter(p=>frame.variables[p]===i).join(' / ')}</div>
            <div className={`rounded border px-2 py-2 font-mono ${frame.variables.mid===i ? 'border-amber-400 bg-amber-500/15' : 'border-white/20'}`}>{n}</div>
            <div className="text-xs opacity-70">{i}</div>
          </div>)}</div> : <div className="text-xl font-mono">{String(v)}</div>}
        </div>)}
        {frame.event?.condition !== undefined && <p>Condition evaluated to <strong>{String(frame.event.condition)}</strong>.</p>}
        {frame.event?.error && <p role="alert">{frame.event.error}</p>}
        <div className="rounded border border-white/15 p-3"><h3 className="font-semibold">Output</h3><pre className="whitespace-pre-wrap">{frame.output.map(v=>JSON.stringify(v)).join('\n') || 'No output yet'}</pre></div>
      </div>
    </div>
    <div className="flex flex-wrap gap-2">
      {([['reset','Reset'],['step_backward','Previous step'],['step_forward','Next step']] as const).map(([action,label]) =>
        <button key={action} type="button" disabled={busy || !frame.allowed_actions.includes(action)} onClick={()=>void act(action)} className="rounded-lg border border-sky-500/50 px-4 py-2 disabled:opacity-40">{label}</button>)}
    </div>
    {error && <p role="alert">{error}</p>}
    <p className="text-sm opacity-75">Exploration is not a graded assessment. Predict or solve an independent task to demonstrate understanding.</p>
  </section>;
}
