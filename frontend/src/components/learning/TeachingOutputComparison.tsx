/** Compare public authored output only. This is not an assessment judge. */
export function normalizeTeachingOutput(value:string) {
  return value.replace(/\r\n/g,"\n").trim().split(/\n/).map(line=>line.trim()).join("\n");
}

export function firstOutputDifference(expected:string, actual:string) {
  if (expected === actual) return null;
  const expectedLines = expected.split("\n"), actualLines = actual.split("\n");
  for (let row=0; row<Math.max(expectedLines.length, actualLines.length); row++) {
    const left = expectedLines[row], right = actualLines[row];
    if (left === right) continue;
    const a = Array.from(left ?? ""), b = Array.from(right ?? "");
    let column = 0;
    while (column < Math.min(a.length,b.length) && a[column] === b[column]) column++;
    // Bounded windows around the first differing character, even on a long line.
    const excerpt = (line:string|undefined, characters:string[]) => line === undefined ? "(line absent)" :
      `${column>40?"…":""}${JSON.stringify(characters.slice(Math.max(0,column-40),column+41).join(""))}${characters.length>column+41?"…":""}`;
    return {line:row+1, column:column+1, expected:excerpt(left,a), actual:excerpt(right,b)};
  }
  return null;
}

export default function TeachingOutputComparison({expected,actual,exact=false,failed=false,truncated=false}:{
  expected:string; actual:string; exact?:boolean; failed?:boolean; truncated?:boolean;
}) {
  if (failed) return <p className="text-sm">Execution failed. Fix the reported error before comparing output.</p>;
  if (truncated) return <p className="text-sm">Output truncated; comparison unavailable.</p>;
  const normalize = exact ? (value:string)=>value.replace(/\r\n/g,"\n").replace(/\n$/,"") : normalizeTeachingOutput;
  const difference = firstOutputDifference(normalize(expected),normalize(actual));
  if (!difference) return <p className="text-sm">Observed output matches the authored example.</p>;
  return <section aria-label="First output difference" className="space-y-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-slate-900">
    <h5 className="text-sm font-semibold">Observed output differs from the authored example.</h5>
    <p className="text-xs">First difference: line {difference.line}, character {difference.column}. {exact?"Spaces are significant; one final newline is ignored.":"Surrounding line whitespace is ignored."}</p>
    <dl className="grid gap-2 sm:grid-cols-2">
      <div><dt className="text-xs font-semibold">Authored output</dt><dd className="mt-1 whitespace-pre-wrap break-all font-mono text-sm">{difference.expected}</dd></div>
      <div><dt className="text-xs font-semibold">Observed output</dt><dd className="mt-1 whitespace-pre-wrap break-all font-mono text-sm">{difference.actual}</dd></div>
    </dl>
    <p className="text-xs">This locates an output difference, not the source of the error. Compare the code and input next.</p>
  </section>;
}
