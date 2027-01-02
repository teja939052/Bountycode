import { useId, useState } from "react";
import { runLab } from "../bc2/content_enrichment_v2/engines.mjs";
import type { PracticeFrame } from "../../services/api/releasedPractice";
import VisualReplay from "./VisualReplay";

type Placement = "ON" | "WHERE";
type JoinTrace = {
  frames: {
    title: string;
    detail: string;
    rows: [number | null, number | null][];
    rowIds: string[];
    stage: "join" | "filter" | "result";
  }[];
  result: [number | null, number | null][];
};

export default function LeftJoinExperiment() {
  const helpId = useId();
  const [left, setLeft] = useState("1, 2, 3");
  const [right, setRight] = useState("1, 2, 2");
  const [minimum, setMinimum] = useState("2");
  const [placement, setPlacement] = useState<Placement>("ON");
  const [prediction, setPrediction] = useState("");
  const [trace, setTrace] = useState<JoinTrace | null>(null);
  const [error, setError] = useState("");
  const source = [
    "SELECT l.key, r.key",
    "FROM left_rows l",
    "LEFT JOIN right_rows r",
    "  ON l.key = r.key",
    `  ${placement === "ON" ? "AND" : "WHERE"} r.key >= ${minimum.trim() || "?"}`,
  ].join("\n");

  function invalidate() {
    setTrace(null);
    setError("");
  }

  function reveal() {
    invalidate();
    try {
      const wholeNumberList = (value: string) => value.trim() === "" || value.split(",").every(item => /^-?\\d+$/.test(item.trim()));
      if (!wholeNumberList(left) || !wholeNumberList(right) || !/^-?\\d+$/.test(minimum.trim())) throw new Error("Use whole numbers");
      if (left.split(",").filter(value => value.trim()).length > 12 || right.split(",").filter(value => value.trim()).length > 12) throw new Error("Use up to 12 whole numbers per table.");
      setTrace(runLab("sqlJoin", {
        left, right, mode: "LEFT", filterPlacement: placement, minimumRightKey: minimum,
      }) as JoinTrace);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to build the join trace.");
    }
  }

  const frames: PracticeFrame[] = trace?.frames.map(frame => ({
    layout: "relation",
    caption: `${frame.title}. ${frame.detail}`,
    source_line: frame.stage === "join" ? (placement === "ON" ? 5 : 4) : frame.stage === "filter" ? 5 : 1,
    cells: frame.rows.map(([leftKey, rightKey], index) => ({
      label: frame.rowIds[index],
      value: `${leftKey ?? "NULL"} | ${rightKey ?? "NULL"}`,
    })),
  })) ?? [];

  return <div className="space-y-4">
    <p className="text-sm">Keep every left row while matching eligible right rows. Move the same predicate between <code>ON</code> and <code>WHERE</code> and predict how many rows survive.</p>
    <div className="grid gap-3 sm:grid-cols-3">
      <label className="text-sm font-medium">Left keys
        <input className="mt-1 block w-full rounded border bg-white p-2 font-mono" value={left} aria-describedby={helpId} onChange={event => { setLeft(event.target.value); invalidate(); }} />
      </label>
      <label className="text-sm font-medium">Right keys
        <input className="mt-1 block w-full rounded border bg-white p-2 font-mono" value={right} aria-describedby={helpId} onChange={event => { setRight(event.target.value); invalidate(); }} />
      </label>
      <label className="text-sm font-medium">Minimum right key
        <input className="mt-1 block w-full rounded border bg-white p-2 font-mono" value={minimum} inputMode="numeric" onChange={event => { setMinimum(event.target.value); invalidate(); }} />
      </label>
    </div>
    <p id={helpId} className="text-xs text-slate-700">Use up to 12 comma-separated whole numbers per table. Repeat a key to create distinct rows with that key. A blank field represents an empty table.</p>
    <label className="block text-sm font-medium">Filter placement
      <select className="ml-2 rounded border bg-white p-2" value={placement} onChange={event => { setPlacement(event.target.value as Placement); invalidate(); }}>
        <option value="ON">ON</option>
        <option value="WHERE">WHERE</option>
      </select>
    </label>
    {!trace && <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-white"><code>{source}</code></pre>}
    <form className="flex flex-wrap items-end gap-3" onSubmit={event => { event.preventDefault(); reveal(); }}>
      <label className="text-sm font-medium">Predicted result rows
        <input className="mt-1 block w-24 rounded border bg-white p-2 font-mono" type="number" min={0} max={144} required value={prediction} onChange={event => { setPrediction(event.target.value); invalidate(); }} />
      </label>
      <button type="submit" disabled={!prediction.trim()} className="min-h-11 rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Compare prediction</button>
    </form>
    {error && <p role="alert" className="text-sm text-red-800">{error}</p>}
    {trace && <>
      <p role="status" className="text-sm font-semibold">
        {Number(prediction) === trace.result.length ? "Correct." : `You predicted ${prediction}.`} The result contains {trace.result.length} row(s).
      </p>
      <p className="text-xs">L and R identify positions in the source tables. Each pair shows left key | right key.</p>
      <VisualReplay title="LEFT JOIN trace" source={source} frames={frames} />
    </>}
    <p className="text-xs text-slate-700">Computed teaching model for this query shape. For SQL execution, use the lesson query editor when available.</p>
  </div>;
}
