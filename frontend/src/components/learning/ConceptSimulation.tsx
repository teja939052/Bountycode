import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from "lucide-react";

type Scalar = string | number | boolean | null;
type Params = Record<string, any>;

export type SimulationFrame = {
  label: string;
  detail: string;
  values?: Record<string, Scalar | unknown>;
  highlight?: number[];
  tone?: "orange" | "green" | "blue" | "rose";
};

export type ConceptSimulationProps = {
  params: Params;
  widgetId?: string;
  engineId?: string | null;
  reducedMotion?: boolean;
  onEvidence?: (event: { type: "frame" | "challenge"; index: number; label: string }) => void;
};

const palette = {
  ink: "#252b32",
  muted: "#6a5b4d",
  orange: "#e87524",
  orangeWash: "#fff0e3",
  border: "#ead9c6",
  canvas: "#fffaf4",
  green: "#267b52",
  greenWash: "#edf8f0",
  blue: "#256b87",
  blueWash: "#edf7fb",
  rose: "#a84455",
  roseWash: "#fff0f2",
};

function asText(value: unknown): string {
  if (typeof value === "string") return value;
  if (value === null || value === undefined) return "—";
  return JSON.stringify(value);
}

function numericArray(value: unknown): number[] {
  return Array.isArray(value) ? value.map(Number).filter(Number.isFinite) : [];
}

function arrayFrames(params: Params): SimulationFrame[] {
  const original = numericArray(params.array);
  if (!original.length) return [];
  const algorithm = String(params.algorithm || "traverse").toLowerCase();
  const frames: SimulationFrame[] = [{ label: "Initial state", detail: `The sequence starts as [${original.join(", ")}].`, values: { algorithm }, tone: "blue" }];
  const values = [...original];
  const requiresSortedInput = algorithm.includes("binary") || algorithm.includes("pointer");
  if (requiresSortedInput && values.some((value, index) => index > 0 && values[index - 1] > value)) {
    const concept = algorithm.includes("binary") ? "Binary search" : "The two-pointer sum trace";
    return [{ label: "Sorted input required", detail: `${concept} can discard or move ranges safely only when the sequence is sorted. Sort the values or author a different verified trace.`, values: { algorithm, array: original, supported: false }, tone: "rose" }];
  }
  const push = (label: string, detail: string, highlight: number[], tone: SimulationFrame["tone"] = "orange") => frames.push({ label, detail, values: { array: [...values], algorithm }, highlight, tone });

  if (algorithm.includes("binary")) {
    let lo = 0;
    let hi = values.length - 1;
    const target = Number(params.target ?? values[Math.floor(values.length / 2)]);
    while (lo <= hi && frames.length < 12) {
      const mid = Math.floor((lo + hi) / 2);
      push(`Check index ${mid}`, `Compare target ${target} with ${values[mid]}; discard only the half that cannot contain it.`, [lo, mid, hi]);
      if (values[mid] === target) break;
      if (values[mid] < target) lo = mid + 1;
      else hi = mid - 1;
    }
    return frames;
  }
  if (algorithm.includes("window")) {
    const width = Math.max(1, Number(params.window_size || 3));
    for (let left = 0; left <= values.length - width; left += 1) {
      const right = left + width - 1;
      push(`Window ${left}–${right}`, `The active window moves without losing its fixed width. Sum = ${values.slice(left, right + 1).reduce((a, b) => a + b, 0)}.`, Array.from({ length: width }, (_, i) => left + i));
    }
    return frames;
  }
  if (algorithm.includes("pointer")) {
    let left = 0;
    let right = values.length - 1;
    const target = Number(params.target ?? values[left] + values[right]);
    while (left < right && frames.length < 12) {
      const sum = values[left] + values[right];
      push(`Compare ${left} + ${right}`, `${values[left]} + ${values[right]} = ${sum}; move the pointer that can change the sum toward ${target}.`, [left, right]);
      if (sum === target) break;
      if (sum < target) left += 1;
      else right -= 1;
    }
    return frames;
  }
  if (algorithm.includes("sort")) {
    const kind = algorithm.replace(/[-\s]/g, "_");
    if (!["bubble_sort", "insertion_sort", "selection_sort", "merge_sort", "quick_sort"].includes(kind)) {
      return [{ label: "Unsupported sorting algorithm", detail: `No verified state machine is registered for ${algorithm}. This lesson must remain out of release until its engine is authored.`, values: { algorithm, array: original }, tone: "rose" }];
    }
    if (kind === "bubble_sort") {
      for (let pass = 0; pass < values.length - 1; pass += 1) {
        let changed = false;
        for (let index = 0; index < values.length - pass - 1; index += 1) {
          push(`Compare ${index} and ${index + 1}`, `The bubble sort compares adjacent values; the sorted suffix begins at ${values.length - pass}.`, [index, index + 1]);
          if (values[index] > values[index + 1]) {
            [values[index], values[index + 1]] = [values[index + 1], values[index]];
            changed = true;
            push("Swap adjacent values", `Move the larger value right while preserving the sorted suffix.`, [index, index + 1], "green");
          }
        }
        if (!changed) break;
      }
    } else if (kind === "insertion_sort") {
      for (let index = 1; index < values.length; index += 1) {
        const key = values[index];
        let cursor = index - 1;
        push(`Take key at ${index}`, `Insertion sort keeps the prefix before ${index} sorted, then inserts ${key}.`, [index]);
        while (cursor >= 0 && values[cursor] > key) {
          values[cursor + 1] = values[cursor];
          push(`Shift ${cursor} right`, `${values[cursor]} is greater than the key, so shift it to make a slot.`, [cursor, cursor + 1]);
          cursor -= 1;
        }
        values[cursor + 1] = key;
        push(`Insert key at ${cursor + 1}`, `The sorted prefix now ends at ${index}.`, [cursor + 1], "green");
      }
    } else if (kind === "selection_sort") {
      for (let start = 0; start < values.length - 1; start += 1) {
        let min = start;
        for (let index = start + 1; index < values.length; index += 1) {
          push(`Compare candidate ${index}`, `Selection sort searches the unsorted suffix for the smallest value.`, [min, index]);
          if (values[index] < values[min]) min = index;
        }
        if (min !== start) [values[start], values[min]] = [values[min], values[start]];
        push(`Fix position ${start}`, `Place the smallest remaining value at the next sorted position.`, [start, min], "green");
      }
    } else if (kind === "merge_sort") {
      const merge = (left: number, right: number): void => {
        if (right - left <= 1) return;
        const middle = Math.floor((left + right) / 2);
        merge(left, middle);
        merge(middle, right);
        const merged: number[] = [];
        let a = left;
        let b = middle;
        while (a < middle || b < right) {
          if (b >= right || (a < middle && values[a] <= values[b])) merged.push(values[a++]);
          else merged.push(values[b++]);
        }
        values.splice(left, right - left, ...merged);
        push(`Merge ${left}–${right - 1}`, `Merge sort combines two sorted halves into [${merged.join(", ")}].`, Array.from({ length: right - left }, (_, index) => left + index), "green");
      };
      merge(0, values.length);
    } else {
      const partition = (low: number, high: number): void => {
        if (low >= high) return;
        const pivot = values[high];
        let boundary = low;
        for (let index = low; index < high; index += 1) {
          push(`Compare ${index} with pivot`, `Quick sort partitions around pivot ${pivot}; values no greater than it move left.`, [index, high]);
          if (values[index] <= pivot) {
            [values[index], values[boundary]] = [values[boundary], values[index]];
            boundary += 1;
          }
        }
        [values[boundary], values[high]] = [values[high], values[boundary]];
        push(`Place pivot at ${boundary}`, `The pivot is fixed; recursively partition both sides.`, [boundary], "green");
        partition(low, boundary - 1);
        partition(boundary + 1, high);
      };
      partition(0, values.length - 1);
    }
    return frames;
  }
  original.forEach((value, index) => push(`Visit index ${index}`, `Read ${value} without changing the remaining values.`, [index], "blue"));
  return frames;
}

type EvalResult = { ok: boolean; value?: any };

function stripOuterParens(expression: string): string {
  let value = expression.trim();
  while (value.startsWith("(") && value.endsWith(")")) {
    let depth = 0;
    let closesAt = -1;
    for (let index = 0; index < value.length; index += 1) {
      if (value[index] === "(") depth += 1;
      if (value[index] === ")") depth -= 1;
      if (depth === 0) { closesAt = index; break; }
    }
    if (closesAt !== value.length - 1) break;
    value = value.slice(1, -1).trim();
  }
  return value;
}

function splitBinary(expression: string, operators: string[]): [string, string, string] | null {
  let depth = 0;
  let quote = "";
  const ordered = [...operators].sort((left, right) => right.length - left.length);
  for (let index = expression.length - 1; index >= 0; index -= 1) {
    const character = expression[index];
    if (quote) {
      if (character === quote && expression[index - 1] !== "\\") quote = "";
      continue;
    }
    if (character === "'" || character === '"') { quote = character; continue; }
    if (character === ")") { depth += 1; continue; }
    if (character === "(") { depth -= 1; continue; }
    if (depth !== 0) continue;
    for (const operator of ordered) {
      const start = index - operator.length + 1;
      if (start < 0 || expression.slice(start, index + 1) !== operator) continue;
      if ((operator === "+" || operator === "-") && (start === 0 || /[+\-*/%<>=!&|,]/.test(expression[start - 1]))) continue;
      return [expression.slice(0, start).trim(), operator, expression.slice(index + 1).trim()];
    }
  }
  return null;
}

function applyBinary(left: any, operator: string, right: any, language = "c"): EvalResult {
  switch (operator) {
    case "||": return { ok: true, value: Boolean(left) || Boolean(right) };
    case "&&": return { ok: true, value: Boolean(left) && Boolean(right) };
    case "==": return { ok: true, value: left === right };
    case "!=": return { ok: true, value: left !== right };
    case "<": return { ok: true, value: left < right };
    case "<=": return { ok: true, value: left <= right };
    case ">": return { ok: true, value: left > right };
    case ">=": return { ok: true, value: left >= right };
    case "+": return { ok: true, value: left + right };
    case "-": return { ok: true, value: left - right };
    case "*": return { ok: true, value: left * right };
    case "/": {
      if (right === 0) return { ok: false };
      const integerLanguage = !["python", "py"].includes(language.toLowerCase());
      return { ok: true, value: integerLanguage && Number.isInteger(left) && Number.isInteger(right) ? Math.trunc(left / right) : left / right };
    }
    case "%": return { ok: right !== 0, value: right === 0 ? undefined : left % right };
    default: return { ok: false };
  }
}

function expressionInput(value: any): unknown {
  return value && typeof value === "object" ? value : value?.value ?? value;
}

function evaluateExpression(input: unknown, variables: Record<string, any>, language = "c"): EvalResult {
  if (Array.isArray(input)) return { ok: true, value: input };
  if (input !== null && typeof input === "object") {
    const node = input as any;
    if (node.kind === "literal") return { ok: true, value: node.value };
    if (node.kind === "variable") return Object.prototype.hasOwnProperty.call(variables, node.name) ? { ok: true, value: variables[node.name] } : { ok: false };
    if (node.kind === "binary") {
      const left = evaluateExpression(node.left, variables, language);
      const right = evaluateExpression(node.right, variables, language);
      return left.ok && right.ok ? applyBinary(left.value, String(node.operator), right.value, language) : { ok: false };
    }
    if (node.kind === "unary") {
      const value = evaluateExpression(node.operand ?? node.value, variables, language);
      if (!value.ok) return { ok: false };
      return node.operator === "!" ? { ok: true, value: !value.value } : node.operator === "-" ? { ok: true, value: -value.value } : { ok: false };
    }
    return { ok: false };
  }
  if (typeof input !== "string") return { ok: input !== undefined, value: input };
  let expression = stripOuterParens(input);
  if (!expression) return { ok: false };
  if ((expression.startsWith('"') && expression.endsWith('"')) || (expression.startsWith("'") && expression.endsWith("'"))) {
    return { ok: true, value: expression.slice(1, -1) };
  }
  if (expression === "true" || expression === "false") return { ok: true, value: expression === "true" };
  if (expression === "null") return { ok: true, value: null };
  if (/^-?(?:\d+(?:\.\d*)?|\.\d+)$/.test(expression)) return { ok: true, value: Number(expression) };
  if (expression.startsWith("[") && expression.endsWith("]")) {
    try { return { ok: true, value: JSON.parse(expression) }; } catch { return { ok: false }; }
  }
  const indexMatch = expression.match(/^([A-Za-z_$][\w$]*)\[(.*)\]$/);
  if (indexMatch) {
    const source = variables[indexMatch[1]];
    const index = evaluateExpression(indexMatch[2], variables, language);
    if (!index.ok || source === undefined || source === null || !Number.isInteger(index.value) || index.value < 0 || index.value >= source.length) return { ok: false };
    return { ok: true, value: source[index.value] };
  }
  const lengthMatch = expression.match(/^([A-Za-z_$][\w$]*)\.length$/);
  if (lengthMatch && variables[lengthMatch[1]] !== undefined) return { ok: true, value: variables[lengthMatch[1]]?.length ?? 0 };
  for (const operators of [["||"], ["&&"], ["==", "!="], ["<=", ">=", "<", ">"], ["+", "-"], ["*", "/", "%"]]) {
    const split = splitBinary(expression, operators);
    if (!split) continue;
    const left = evaluateExpression(split[0], variables, language);
    const right = evaluateExpression(split[2], variables, language);
    if (!left.ok || !right.ok) return { ok: false };
    return applyBinary(left.value, split[1], right.value, language);
  }
  if (expression.startsWith("!") || expression.startsWith("-")) {
    const value = evaluateExpression(expression.slice(1), variables, language);
    if (!value.ok) return { ok: false };
    return { ok: true, value: expression[0] === "!" ? !value.value : -value.value };
  }
  if (Object.prototype.hasOwnProperty.call(variables, expression)) return { ok: true, value: variables[expression] };
  return { ok: false };
}

function programFrames(params: Params): SimulationFrame[] {
  const program = Array.isArray(params.program) ? params.program : [];
  if (!program.length) return [];
  const language = String(params.language || params.language_id || "c").toLowerCase();
  const frames: SimulationFrame[] = [{ label: "Program ready", detail: "The next action is highlighted before it executes.", values: { variables: params.variables || {}, output: [], callStack: params.call_stack || ["main"], scopeDepth: 1 }, tone: "blue" }];
  let variables: Record<string, any> = { ...(params.variables || {}) };
  const scopes: Array<Record<string, any>> = [variables];
  const stack = Array.isArray(params.call_stack) ? [...params.call_stack] : ["main"];
  const output: any[] = [];
  let steps = 0;
  const visibleVariables = () => Object.assign({}, ...scopes);
  const snapshot = (index: number, op: string, detail: string, tone: SimulationFrame["tone"] = "orange", extra: Record<string, unknown> = {}) => frames.push({ label: `Line ${index + 1} · ${op}`, detail, values: { variables: visibleVariables(), output: [...output], callStack: [...stack], scopeDepth: scopes.length, language, ...extra }, tone });
  const unsupported = (index: number, op: string, detail: string) => { snapshot(index, op, detail, "rose"); return false; };
  const execute = (operation: any, index: number, depth = 0): boolean => {
    if (steps++ >= 80 || depth > 12) return unsupported(index, "limit", "Execution trace truncated at the safety limit; no normal exit is being claimed.");
    const op = String(operation?.op || "step").toLowerCase();
    if (op === "assign") {
      const evaluated = evaluateExpression(expressionInput(operation.expression ?? operation.value), variables, language);
      if (!operation.variable || !evaluated.ok) return unsupported(index, op, "This assignment expression is not supported by the deterministic evaluator.");
      variables[operation.variable] = evaluated.value;
      snapshot(index, op, `${operation.variable} becomes ${asText(evaluated.value)} after evaluating the expression.`);
      return true;
    }
    if (op === "print" || op === "output") {
      const evaluated = evaluateExpression(expressionInput(operation.expression ?? operation.value), variables, language);
      if (!evaluated.ok) return unsupported(index, op, "The output expression could not be evaluated deterministically.");
      output.push(evaluated.value);
      snapshot(index, op, `Append ${asText(evaluated.value)} to program output.`);
      return true;
    }
    if (op === "read" || op === "index") {
      const source = evaluateExpression(expressionInput(operation.array ?? operation.source), variables, language);
      const indexValue = evaluateExpression(expressionInput(operation.index), variables, language);
      if (!source.ok || !indexValue.ok || !Array.isArray(source.value) || !Number.isInteger(indexValue.value) || indexValue.value < 0 || indexValue.value >= source.value.length) return unsupported(index, op, "Bounds error: the indexed read needs an in-range integer index.");
      variables[operation.variable || "readValue"] = source.value[indexValue.value];
      snapshot(index, op, `Read index ${indexValue.value} and bind the value to ${operation.variable || "readValue"}.`);
      return true;
    }
    if (op === "branch" || op === "if") {
      const condition = evaluateExpression(expressionInput(operation.condition), variables, language);
      if (!condition.ok) return unsupported(index, op, "The branch condition is not supported by the deterministic evaluator.");
      const chosen = condition.value ? operation.then : operation.else;
      snapshot(index, op, `Condition evaluates to ${Boolean(condition.value)}; follow the ${condition.value ? "then" : "else"} path.`);
      if (Array.isArray(chosen)) return chosen.every((child: any) => execute(child, index, depth + 1));
      return true;
    }
    if (op === "loop") {
      if (operation.initial && !execute(operation.initial, index, depth + 1)) return false;
      let iterations = 0;
      let conditionSatisfied = false;
      while (iterations < 40) {
        const condition = operation.condition === undefined ? { ok: true, value: iterations < Number(operation.iterations ?? 0) } : evaluateExpression(expressionInput(operation.condition), variables, language);
        if (!condition.ok) return unsupported(index, op, "The loop condition is not supported by the deterministic evaluator.");
        if (!condition.value) {
          conditionSatisfied = true;
          break;
        }
        snapshot(index, op, `Loop iteration ${iterations + 1} begins while the condition is true.`);
        if (Array.isArray(operation.body) && !operation.body.every((child: any) => execute(child, index, depth + 1))) return false;
        if (operation.update) {
          const update = typeof operation.update === "object" ? operation.update : { variable: operation.variable, expression: operation.update };
          if (!execute({ ...update, op: "assign" }, index, depth + 1)) return false;
        }
        iterations += 1;
      }
      if (!conditionSatisfied) return unsupported(index, op, "Trace truncated: execution tracing stopped at the 40-iteration safety limit while the loop condition remained true.");
      snapshot(index, op, `Loop exits after ${iterations} iteration${iterations === 1 ? "" : "s"}.`, "green");
      return true;
    }
    if (op === "call") {
      if (!operation.function) return unsupported(index, op, "A call needs an authored function name.");
      const rawArguments = Array.isArray(operation.args) ? operation.args : operation.arguments && typeof operation.arguments === "object" ? Object.values(operation.arguments) : [];
      const argumentValues = rawArguments.map((arg: any) => evaluateExpression(expressionInput(arg), variables, language));
      if (argumentValues.some((argument: EvalResult) => !argument.ok)) return unsupported(index, op, "A call argument could not be evaluated deterministically.");
      const local: Record<string, any> = {};
      const parameterNames = Array.isArray(operation.parameters) ? operation.parameters : operation.arguments && typeof operation.arguments === "object" ? Object.keys(operation.arguments) : [];
      parameterNames.forEach((name: string, parameterIndex: number) => { local[name] = argumentValues[parameterIndex]?.value; });
      scopes.push(local);
      variables = local;
      stack.push(String(operation.function));
      snapshot(index, op, `Enter ${operation.function}; the caller remains below it on the stack.`);
      if (Array.isArray(operation.body) && !operation.body.every((child: any) => execute(child, index, depth + 1))) return false;
      return true;
    }
    if (op === "return") {
      let returnValue: any = undefined;
      if (operation.expression !== undefined) {
        const evaluated = evaluateExpression(expressionInput(operation.expression), variables, language);
        if (!evaluated.ok) return unsupported(index, op, "The return expression is not supported by the deterministic evaluator.");
        returnValue = evaluated.value;
      }
      if (stack.length > 1 && scopes.length > 1) {
        scopes.pop();
        stack.pop();
        variables = scopes[scopes.length - 1];
        if (operation.assign_to) variables[operation.assign_to] = returnValue;
        else if (returnValue !== undefined) variables.return_value = returnValue;
      } else if (returnValue !== undefined) variables.return_value = returnValue;
      snapshot(index, op, "Resolve the return value, then unwind to the caller.", "green");
      return true;
    }
    if (op === "halt") { snapshot(index, op, "Execution halted at the authored stop point.", "rose"); return false; }
    return unsupported(index, op, `No verified evaluator is registered for the ${op} operation.`);
  };
  let programCounter = 0;
  while (programCounter >= 0 && programCounter < Math.min(program.length, 80) && steps < 80) {
    const operation = program[programCounter];
    const op = String(operation?.op || "step").toLowerCase();
    if ((op === "branch" || op === "if") && Number.isInteger(operation?.if_true) && Number.isInteger(operation?.if_false)) {
      const condition = evaluateExpression(operation.condition, variables, language);
      if (!condition.ok) { unsupported(programCounter, op, "The branch condition is not supported by the deterministic evaluator."); break; }
      snapshot(programCounter, op, `Condition evaluates to ${Boolean(condition.value)}; jump to line ${(condition.value ? operation.if_true : operation.if_false) + 1}.`);
      steps += 1;
      programCounter = Number(condition.value ? operation.if_true : operation.if_false);
      continue;
    }
    if (op === "jump" && Number.isInteger(operation?.target)) {
      snapshot(programCounter, op, `Jump to line ${Number(operation.target) + 1} without changing the variable state.`);
      steps += 1;
      programCounter = Number(operation.target);
      continue;
    }
    const completed = execute(operation, programCounter);
    programCounter += 1;
    if (!completed) break;
  }
  if (steps >= 80 && frames[frames.length - 1]?.tone !== "rose") snapshot(programCounter, "limit", "Execution trace truncated at the safety limit; no normal exit is being claimed.", "rose", { truncated: true });
  return frames;
}

function graphFrames(params: Params): SimulationFrame[] {
  const graphMap = params.graph && typeof params.graph === "object" && !Array.isArray(params.graph) ? params.graph : null;
  const nodeObjects = Array.isArray(params.nodes) ? params.nodes : graphMap ? Object.keys(graphMap) : [];
  const nodes = nodeObjects.map((node: any) => String(node?.id ?? node?.value ?? node));
  const edges = Array.isArray(params.edges) ? params.edges : graphMap ? Object.entries(graphMap).flatMap(([from, neighbors]) => (Array.isArray(neighbors) ? neighbors : []).map((to) => ({ from, to }))) : [];
  if (!nodes.length) return [];
  const start = String(params.start || params.start_node || nodes[0]);
  const algorithm = String(params.algorithm || params.kind || "bfs").toLowerCase().replace(/_v\d+$/, "");
  if (!algorithm.includes("bfs") && !algorithm.includes("dfs")) return [{ label: "Unsupported graph traversal", detail: `No verified state machine is registered for ${algorithm}; this lesson must remain out of release until its engine is authored.`, values: { supported: false, algorithm }, tone: "rose" }];
  const adjacency = new Map<string, string[]>();
  nodes.forEach((node) => adjacency.set(node, []));
  edges.forEach((edge: any) => {
    if ((!Array.isArray(edge) || edge.length < 2) && (!edge || typeof edge !== "object")) return;
    const from = String(edge.from ?? edge[0]);
    const to = String(edge.to ?? edge[1]);
    adjacency.get(from)?.push(to);
    if (params.undirected || edge.directed === false) adjacency.get(to)?.push(from);
  });
  const frames: SimulationFrame[] = [{ label: `Start ${algorithm.toUpperCase()} traversal`, detail: `Begin at ${start}; mark a node visited when it is removed from the ${algorithm === "dfs" ? "stack" : "queue"}.`, values: { algorithm, visited: [], frontier: [start] }, tone: "blue" }];
  const visited = new Set<string>();
  const frontier = [start];
  while (frontier.length && frames.length < nodes.length + 2) {
    const node = algorithm === "dfs" ? frontier.pop()! : frontier.shift()!;
    if (visited.has(node)) continue;
    visited.add(node);
    const neighbors = adjacency.get(node) || [];
    const orderedNeighbors = algorithm === "dfs" ? [...neighbors].reverse() : neighbors;
    orderedNeighbors.forEach((neighbor) => { if (!visited.has(neighbor) && !frontier.includes(neighbor)) frontier.push(neighbor); });
    frames.push({ label: `Visit ${node}`, detail: `Record ${node}, then add unvisited neighbors ${neighbors.join(", ") || "none"}.`, values: { algorithm, visited: [...visited], frontier: [...frontier] }, highlight: [nodes.indexOf(node)], tone: "green" });
  }
  return frames;
}

function recursionFrames(params: Params): SimulationFrame[] {
  const input = Number(params.input_value ?? params.n ?? 0);
  const kind = String(params.function_type || params.recursion || "factorial").toLowerCase();
  if (!Number.isFinite(input) || input < 0 || input > 12 || (kind.includes("fibonacci") && input > 8)) return [{ label: "Unsupported recursion input", detail: "The authored recursion example must provide a bounded non-negative integer for a safe trace.", values: { input }, tone: "rose" }];
  if (kind.includes("fibonacci")) {
    const frames: SimulationFrame[] = [];
    const callStack: number[] = [];
    const trace = (value: number): number => {
      callStack.push(value);
      frames.push({ label: `Call fibonacci(${value})`, detail: value < 2 ? `Base case: fibonacci(${value}) returns ${value}.` : "Push both smaller subproblems before combining their results.", values: { callStack: callStack.map((item) => `fibonacci(${item})`) }, tone: value < 2 ? "blue" : "orange" });
      const result = value < 2 ? value : trace(value - 1) + trace(value - 2);
      callStack.pop();
      frames.push({ label: `Return fibonacci(${value})`, detail: `Unwind this frame with result ${result}.`, values: { callStack: callStack.map((item) => `fibonacci(${item})`), result }, tone: "green" });
      return result;
    };
    trace(input);
    return frames;
  }
  if (kind.includes("factorial")) {
    const frames: SimulationFrame[] = [{ label: "Enter recursive function", detail: `Push the first call with n = ${input}; each call must reach a base case.`, values: { callStack: [`${kind}(${input})`], input }, tone: "blue" }];
    const stack: number[] = [];
    for (let value = input; value > (kind.includes("fibonacci") ? 1 : 0); value -= 1) {
      stack.push(value);
      frames.push({ label: `Call ${kind}(${value})`, detail: `No base case yet; push the next smaller problem onto the call stack.`, values: { callStack: stack.map((item) => `${kind}(${item})`), input }, tone: "orange" });
    }
    let result = 1;
    for (let index = stack.length - 1; index >= 0; index -= 1) {
      result *= stack[index];
      frames.push({ label: `Return from ${kind}(${stack[index]})`, detail: `Unwind one frame and combine its result with the caller.`, values: { callStack: stack.slice(0, index).map((item) => `${kind}(${item})`), result }, tone: "green" });
    }
    return frames;
  }
  return [{ label: "Unsupported recursion model", detail: `No verified recursion trace is registered for ${kind}; this lesson must remain blocked until its state machine is authored.`, values: { functionType: kind }, tone: "rose" }];
}

function experimentFrames(params: Params): SimulationFrame[] {
  const scenario = String(params.scenario || "").toLowerCase();
  if (scenario === "binary_search" && Array.isArray(params.a)) return arrayFrames({ array: params.a, algorithm: "binary_search", target: params.target });
  if (scenario === "loop") {
    const limit = Number(params.limit);
    if (!Number.isFinite(limit) || limit < 0 || limit > 100) return [{ label: "Unsupported loop input", detail: "The authored loop limit must be a bounded non-negative number.", values: { supported: false, limit }, tone: "rose" }];
    let i = 1;
    let sum = 0;
    const inclusive = params.inclusive !== false;
    const frames: SimulationFrame[] = [{ label: "Initialize accumulator", detail: "Start with sum = 0 and i = 1 before testing the loop boundary.", values: { variables: { sum, i }, output: [] }, tone: "blue" }];
    while (inclusive ? i <= limit : i < limit) {
      sum += i;
      frames.push({ label: `Add ${i}`, detail: `The loop body adds i to sum, giving sum = ${sum}.`, values: { variables: { sum, i }, output: [] }, tone: "orange" });
      i += 1;
    }
    frames.push({ label: "Print accumulator", detail: `The loop exits when i = ${i}; print the final sum ${sum}.`, values: { variables: { sum, i }, output: [sum] }, tone: "green" });
    return frames;
  }
  return [{ label: "Unsupported program experiment", detail: `No verified program experiment is registered for ${scenario || "this scenario"}; the lesson is blocked from release.`, values: { supported: false, scenario }, tone: "rose" }];
}

function dpFrames(params: Params): SimulationFrame[] {
  const target = Math.max(1, Number(params.target || 6));
  const coins = numericArray(params.coins).filter((coin) => coin > 0);
  if (!coins.length) return [];
  const table = Array(target + 1).fill(null) as Array<number | null>;
  table[0] = 0;
  const frames: SimulationFrame[] = [{ label: "Define the base case", detail: "Amount 0 needs zero coins; every later cell depends on smaller amounts.", values: { table: [...table] }, highlight: [0], tone: "blue" }];
  for (let amount = 1; amount <= target; amount += 1) {
    const candidates = coins.filter((coin) => coin <= amount).map((coin) => table[amount - coin]).filter((value): value is number => value !== null).map((value) => value + 1);
    table[amount] = candidates.length ? Math.min(...candidates) : null;
    frames.push({ label: `Compute amount ${amount}`, detail: `Read already-computed dependencies, then store ${table[amount] ?? "no solution"}.`, values: { table: [...table] }, highlight: [amount], tone: "orange" });
  }
  return frames;
}

function dnsFrames(params: Params): SimulationFrame[] {
  const records = Array.isArray(params.records) ? params.records : [];
  const clock = Number(params.clock_seconds || 0);
  return records.map((record: any, index) => {
    const ttl = Number(record?.ttl_seconds || 0);
    const remaining = Math.max(0, ttl - clock);
    return { label: String(record?.host || `Record ${index + 1}`), detail: remaining ? `Cache hit: ${remaining}s remain before this record expires.` : "Cache miss: TTL expired; resolve the record again.", values: { address: record?.address, ttl, remaining }, highlight: [index], tone: remaining ? "green" : "rose" };
  });
}

function memoryFrames(params: Params): SimulationFrame[] {
  const values = numericArray(params.initial_values || params.array_values);
  const pointerIndex = Number(params.initial_pointers?.p ?? params.initial_pointers?.index ?? 0);
  if (!values.length) return [];
  return [
    { label: "Allocate memory", detail: `The array begins at address ${params.base_address ?? "base"}; each element advances by ${params.element_size ?? 1} bytes.`, values: { baseAddress: params.base_address, elementSize: params.element_size, values }, tone: "blue" },
    ...values.map((value, index) => ({ label: `Address ${Number(params.base_address || 0) + index * Number(params.element_size || 1)}`, detail: `Index ${index} stores ${value}; dereferencing the pointer reads the value, not the address itself.`, values: { index, address: Number(params.base_address || 0) + index * Number(params.element_size || 1), value }, highlight: [index], tone: index === pointerIndex ? "orange" as const : "green" as const })),
  ];
}

function referenceFrames(params: Params): SimulationFrame[] {
  const names = Array.isArray(params.stack) ? params.stack : [];
  const heap = Array.isArray(params.heap) ? params.heap.map((object: any) => ({ ...object, fields: object?.fields ? { ...object.fields } : object?.fields })) : [];
  if (!names.length && !heap.length) return [];
  const frames: SimulationFrame[] = [{ label: "Bind names to objects", detail: "Names live in the stack frame; the mutable object lives in the heap.", values: { stack: names, heap }, tone: "blue" }];
  const mutation = params.mutation && typeof params.mutation === "object" ? params.mutation : null;
  if (mutation) {
    const targetId = String(mutation.object_id || mutation.object || mutation.id || "");
    const targetIndex = heap.findIndex((object: any) => String(object?.id || object?.name || object?.address) === targetId);
    if (targetIndex < 0) return [{ label: "Invalid mutation target", detail: "The authored mutation must name an existing heap object; no object was changed.", values: { supported: false, mutation }, tone: "rose" }];
    const target = heap[targetIndex];
    const before = JSON.parse(JSON.stringify(target));
    if (mutation.field) target.fields = { ...(target.fields || {}), [mutation.field]: mutation.value };
    else if (Object.prototype.hasOwnProperty.call(mutation, "value")) target.value = mutation.value;
    else return [{ label: "Unsupported mutation", detail: "The authored mutation needs a field or value to change; no object was changed.", values: { supported: false, mutation }, tone: "rose" }];
    const observers = Array.isArray(target.referencedBy) ? target.referencedBy : [];
    frames.push({ label: `Mutate ${target?.id || target?.name || `object ${targetIndex + 1}`}`, detail: `${observers.length ? observers.join(", ") : "No named references"} observes the same object after the mutation; reassignment and object mutation remain distinct.`, values: { before, after: target, observers, stack: names, heap }, highlight: [targetIndex], tone: "orange" });
  } else {
    heap.forEach((object: any, index) => frames.push({ label: `Inspect ${object?.id || object?.name || `object ${index + 1}`}`, detail: "No mutation is authored for this frame; inspect aliases before changing the object.", values: { object, names }, highlight: [index], tone: "orange" }));
  }
  frames.push({ label: "Check aliasing", detail: "Compare object identity, not just equal-looking values, before choosing copy or mutation.", values: { names, heap }, tone: "green" });
  return frames;
}

function dispatchFrames(params: Params): SimulationFrame[] {
  const objects = Array.isArray(params.objects) ? params.objects : [];
  const classes = Array.isArray(params.classes) ? params.classes : [];
  if (!objects.length) return [];
  return [
    { label: "Hold the reference", detail: "The static reference type and the runtime object type can differ.", values: { classes, objects }, tone: "blue" },
    ...objects.map((object: any, index) => ({ label: `Dispatch ${object?.id || "object"}`, detail: `Resolve the method against runtime type ${object?.class || object?.dynamic_type || "unknown"}, then invoke the matching implementation.`, values: { staticType: object?.static_type, dynamicType: object?.dynamic_type || object?.class, object }, highlight: [index], tone: "orange" as const })),
    { label: "Return from method", detail: "The returned behavior is evidence of dynamic dispatch, not a guess from the variable declaration.", values: { dispatched: true }, tone: "green" },
  ];
}

function operatingSystemFrames(params: Params): SimulationFrame[] {
  const processes = Array.isArray(params.processes) ? params.processes : [];
  if (!processes.length || typeof processes[0] !== "object") return [];
  const algorithm = String(params.algorithm || "fcfs").toLowerCase().replaceAll("-", "_");
  const jobs = processes.map((process: any, order: number) => {
    const source = Array.isArray(process) ? { id: process[0], arrival: process[1], burst: process[2] } : process;
    const arrivalValue = Number(source.arrival ?? source.arrival_time ?? 0);
    const burstValue = Number(source.burst ?? source.duration ?? 1);
    return {
    id: String(source.id || `P${order + 1}`),
    arrival: Number.isFinite(arrivalValue) ? Math.max(0, arrivalValue) : 0,
    burst: Number.isFinite(burstValue) ? Math.max(1, burstValue) : 1,
    order,
    };
  });
  const remaining = new Map(jobs.map((job) => [job.id, job.burst]));
  const completion = new Map<string, number>();
  const slices: Array<{ id: string; start: number; end: number }> = [];
  const frames: SimulationFrame[] = [{ label: "Ready queue", detail: `The ${algorithm.replaceAll("_", " ")} rule is evaluated against arrival time, remaining work and tie order.`, values: { algorithm, queue: jobs.slice().sort((a, b) => a.arrival - b.arrival || a.order - b.order).map((job) => job.id) }, tone: "blue" }];
  const addSlice = (job: typeof jobs[number], start: number, end: number) => {
    const previous = slices[slices.length - 1];
    if (previous?.id === job.id && previous.end === start) previous.end = end;
    else slices.push({ id: job.id, start, end });
    frames.push({ label: `Run ${job.id} · ${start}–${end}`, detail: `Execute ${job.id} from time ${start} to ${end}; arrival time is respected before the next choice.`, values: { process: job, start, end, remaining: remaining.get(job.id), algorithm }, highlight: [job.order], tone: "orange" });
  };
  let clock = Math.min(...jobs.map((job) => job.arrival));
  const unfinished = () => jobs.filter((job) => !completion.has(job.id));
  if (algorithm.includes("round")) {
    const quantum = Math.max(1, Number(params.quantum ?? params.time_quantum ?? 2));
    const queue: typeof jobs = [];
    const arrivals = jobs.slice().sort((a, b) => a.arrival - b.arrival || a.order - b.order);
    let arrivalIndex = 0;
    const enqueue = () => { while (arrivalIndex < arrivals.length && arrivals[arrivalIndex].arrival <= clock) queue.push(arrivals[arrivalIndex++]); };
    enqueue();
    while (unfinished().length) {
      if (!queue.length) { clock = arrivals[arrivalIndex].arrival; enqueue(); }
      const job = queue.shift()!;
      const start = clock;
      const duration = Math.min(quantum, remaining.get(job.id)!);
      clock += duration;
      remaining.set(job.id, remaining.get(job.id)! - duration);
      addSlice(job, start, clock);
      enqueue();
      if (remaining.get(job.id)! > 0) queue.push(job);
      else completion.set(job.id, clock);
    }
  } else if (algorithm.includes("srtf") || algorithm.includes("preempt")) {
    while (unfinished().length) {
      const available = jobs.filter((job) => !completion.has(job.id) && job.arrival <= clock && remaining.get(job.id)! > 0).sort((a, b) => remaining.get(a.id)! - remaining.get(b.id)! || a.arrival - b.arrival || a.order - b.order);
      if (!available.length) { clock += 1; continue; }
      const job = available[0];
      const start = clock;
      clock += 1;
      remaining.set(job.id, remaining.get(job.id)! - 1);
      addSlice(job, start, clock);
      if (remaining.get(job.id) === 0) completion.set(job.id, clock);
    }
  } else {
    while (unfinished().length) {
      const available = jobs.filter((job) => !completion.has(job.id) && job.arrival <= clock).sort((a, b) => algorithm.includes("sjf") ? (a.burst - b.burst || a.arrival - b.arrival || a.order - b.order) : (a.arrival - b.arrival || a.order - b.order));
      if (!available.length) { clock = Math.min(...unfinished().map((job) => job.arrival)); continue; }
      const job = available[0];
      const start = clock;
      clock += remaining.get(job.id)!;
      remaining.set(job.id, 0);
      completion.set(job.id, clock);
      addSlice(job, start, clock);
    }
  }
  const metrics = jobs.map((job) => ({ id: job.id, arrival: job.arrival, burst: job.burst, completion: completion.get(job.id), waiting: (completion.get(job.id)! - job.arrival - job.burst) }));
  frames.push({ label: "Compare schedule", detail: `The ${algorithm.replaceAll("_", " ")} schedule completes with arrival-aware waiting times.`, values: { algorithm, quantum: params.quantum, gantt: slices, metrics, complete: true }, tone: "green" });
  return frames;
}

function rowObject(table: any, row: any): Record<string, any> {
  if (row && typeof row === "object" && !Array.isArray(row)) return { ...row };
  const columns = Array.isArray(table?.columns) ? table.columns : [];
  return columns.reduce((result: Record<string, any>, column: string, index: number) => ({ ...result, [column]: row?.[index] }), {});
}

function tableRows(table: any): Record<string, any>[] {
  return (Array.isArray(table?.rows) ? table.rows : []).map((row: any) => rowObject(table, row));
}

function compareValue(left: any, operator: string, right: any): boolean {
  if (operator === "=") return left === right;
  if (operator === "!=") return left !== right;
  if (operator === ">") return left > right;
  if (operator === ">=") return left >= right;
  if (operator === "<") return left < right;
  if (operator === "<=") return left <= right;
  return false;
}

function sqlFrames(params: Params): SimulationFrame[] {
  const sourceTables = params.tables || (params.left || params.right ? { left: params.left || [], right: params.right || [] } : null);
  const tables = Array.isArray(sourceTables) ? sourceTables : sourceTables && typeof sourceTables === "object" ? Object.entries(sourceTables).map(([name, rows]) => ({ name, rows, columns: Array.isArray(rows) && rows[0] && typeof rows[0] === "object" ? Object.keys(rows[0] as object) : [] })) : [];
  const frames: SimulationFrame[] = [{ label: "Inspect relation", detail: `Start with ${tables.length} authored table${tables.length === 1 ? "" : "s"}; transform rows only after choosing the operation.`, values: { operation: params.operation }, tone: "blue" }];
  tables.forEach((table: any, index) => frames.push({ label: `Read ${table?.name || `table ${index + 1}`}`, detail: `Read ${tableRows(table).length} row${tableRows(table).length === 1 ? "" : "s"} before applying ${params.operation || "the query"}.`, values: { columns: table?.columns, rows: tableRows(table) }, highlight: [index], tone: "orange" }));
  const requestedOperation = String(params.operation || params.kind || "").toLowerCase().replace(/_v\d+$/, "");
  const operation = requestedOperation === "join" && String(params.join_kind || "").toLowerCase() === "left" ? "left_join" : requestedOperation;
  const findTable = (name: unknown, fallback = 0) => tables.find((table: any) => String(table?.name) === String(name)) || tables[fallback];
  let columns: string[] = [];
  let rows: Record<string, any>[] = [];
  if (operation === "join" || operation === "inner_join" || operation === "left_join") {
    const left = findTable(params.left_table || (params.left ? "left" : undefined), 0);
    const right = findTable(params.right_table || (params.right ? "right" : undefined), 1);
    const leftRows = tableRows(left);
    const rightRows = tableRows(right);
    const leftColumnsForJoin = Array.isArray(left?.columns) ? left.columns : Object.keys(leftRows[0] || {});
    const rightColumnsForJoin = Array.isArray(right?.columns) ? right.columns : Object.keys(rightRows[0] || {});
    const leftKey = String(params.left_key || params.join_on?.left || params.on_column?.left || "");
    const rightKey = String(params.right_key || params.join_on?.right || params.on_column?.right || "");
    if (!leftKey || !rightKey) return [{ ...frames[0], label: "Missing SQL join contract", detail: "This visual requires explicit left and right join columns; no key was guessed and no result was fabricated.", values: { supported: false, operation, required: ["left_key", "right_key"] }, tone: "rose" }];
    const leftColumns = leftColumnsForJoin;
    const rightColumns = rightColumnsForJoin;
    columns = [...leftColumns, ...rightColumns.map((column) => leftColumns.includes(column) ? `${right?.name || "right"}.${column}` : column)];
    leftRows.forEach((leftRow) => {
      const matches = rightRows.filter((rightRow) => leftRow[leftKey] !== null && leftRow[leftKey] !== undefined && rightRow[rightKey] !== null && rightRow[rightKey] !== undefined && leftRow[leftKey] === rightRow[rightKey]);
      if (matches.length) matches.forEach((rightRow) => {
        const joined: Record<string, any> = { ...leftRow };
        rightColumns.forEach((column) => { joined[leftColumns.includes(column) ? `${right?.name || "right"}.${column}` : column] = rightRow[column]; });
        rows.push(joined);
      });
      if (!matches.length && operation === "left_join") {
        const joined: Record<string, any> = { ...leftRow };
        rightColumns.forEach((column) => { joined[leftColumns.includes(column) ? `${right?.name || "right"}.${column}` : column] = null; });
        rows.push(joined);
      }
    });
    frames.push({ label: "Match join keys", detail: `Compare ${leftKey} with ${rightKey}; emit one row for each matching pair.`, values: { leftKey, rightKey, matches: rows }, tone: "orange" });
  } else if (operation === "filter" || operation === "where") {
    const table = findTable(params.table || params.source_table);
    const sourceRows = tableRows(table);
    const condition = params.condition || params.predicate;
    if (!condition?.column || !condition?.operator) return [{ ...frames[0], label: "Unsupported SQL filter", detail: "A filter visual needs an authored column, operator and value; no result was fabricated.", values: { supported: false, operation }, tone: "rose" }];
    columns = Array.isArray(table?.columns) ? table.columns : Object.keys(sourceRows[0] || {});
    rows = sourceRows.filter((row) => compareValue(row[condition.column], String(condition.operator), condition.value));
    frames.push({ label: "Apply predicate", detail: `Keep rows where ${condition.column} ${condition.operator} ${asText(condition.value)}.`, values: { condition, before: sourceRows, after: rows }, tone: "orange" });
  } else if (operation === "project" || operation === "select") {
    const table = findTable(params.table || params.source_table);
    const sourceRows = tableRows(table);
    columns = Array.isArray(params.columns) ? params.columns.map(String) : (Array.isArray(table?.columns) ? table.columns : Object.keys(sourceRows[0] || {}));
    rows = sourceRows.map((row) => columns.reduce((result, column) => ({ ...result, [column]: row[column] }), {}));
    frames.push({ label: "Project columns", detail: `Keep only the selected columns: ${columns.join(", ") || "none"}.`, values: { columns, rows }, tone: "orange" });
  } else if (operation === "aggregate" || operation === "group_by") {
    const table = findTable(params.table || params.source_table);
    const sourceRows = tableRows(table);
    const sourceColumns = Array.isArray(table?.columns) ? table.columns : Object.keys(sourceRows[0] || {});
    const inferredGroup = sourceColumns.find((column) => column.endsWith("_id")) || sourceColumns[0] || "";
    const inferredValue = sourceColumns.find((column) => column !== inferredGroup && sourceRows.some((row) => typeof row[column] === "number")) || "";
    const groupColumn = String(params.group_by || params.group_column || inferredGroup);
    const valueColumn = String(params.value_column || params.agg_column || inferredValue);
    const aggregate = String(params.aggregate || (valueColumn ? "avg" : "count")).toLowerCase();
    const groups = new Map<any, Record<string, any>[]>();
    sourceRows.forEach((row) => { const key = row[groupColumn]; groups.set(key, [...(groups.get(key) || []), row]); });
    columns = [groupColumn, aggregate];
    rows = [...groups.entries()].map(([key, group]) => {
      const values = group.filter((row) => row[valueColumn] !== null && row[valueColumn] !== undefined && row[valueColumn] !== "").map((row) => Number(row[valueColumn])).filter(Number.isFinite);
      const result = aggregate === "sum" ? values.reduce((sum, value) => sum + value, 0) : aggregate === "avg" ? (values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null) : aggregate === "min" ? (values.length ? Math.min(...values) : null) : aggregate === "max" ? (values.length ? Math.max(...values) : null) : valueColumn ? values.length : group.length;
      return { [groupColumn]: key, [aggregate]: result };
    });
    frames.push({ label: "Aggregate groups", detail: `Group by ${groupColumn} and compute ${aggregate}${valueColumn ? ` of ${valueColumn}` : ""}.`, values: { groupColumn, aggregate, rows }, tone: "orange" });
  } else {
    return [{ ...frames[0], label: "Unsupported SQL operation", detail: `No verified relational operation is registered for ${operation || "this query"}; the lesson is blocked from release.`, values: { supported: false, operation }, tone: "rose" }];
  }
  frames.push({ label: "Result boundary", detail: `The ${operation} result contains ${rows.length} computed row${rows.length === 1 ? "" : "s"}; private grading remains on the server.`, values: { operation, columns, rows, rowCount: rows.length }, tone: "green" });
  return frames;
}

function genericFrames(params: Params, widgetId?: string): SimulationFrame[] {
  const label = String(params.problem_type || params.system_scenario || params.network_scenario || params.algorithm || widgetId || "concept");
  return [
    { label: "Unsupported visual", detail: `No verified state machine is registered for ${label.replaceAll("_", " ")}; this lesson must remain out of release until its engine is authored.`, values: { supported: false, concept: label }, tone: "rose" },
  ];
}

export function buildSimulationFrames(params: Params, widgetId?: string, engineId?: string | null): SimulationFrame[] {
  if (params.network_scenario === "dns_ttl_cache") return dnsFrames(params);
  if (params.array_size && params.initial_values) return memoryFrames(params);
  if (params.stack && params.heap) return referenceFrames(params);
  if (params.objects && params.classes) return dispatchFrames(params);
  if (params.array && ["sort", "binary", "window", "pointer"].some((token) => String(params.algorithm || "").toLowerCase().includes(token))) return arrayFrames(params);
  if (params.program) return programFrames(params);
  if (params.kind === "program" && params.scenario) return experimentFrames(params);
  if (params.recursion || params.function_type) return recursionFrames(params);
  if ((params.nodes && params.edges) || params.graph || String(engineId || params.kind || "").toLowerCase().startsWith("bfs")) return graphFrames({ ...params, algorithm: params.algorithm || params.kind || engineId });
  if (params.coins && params.target) return dpFrames(params);
  if (params.tables || params.left || params.right || ["join", "aggregate", "group_by", "filter", "select", "project"].some((token) => String(params.kind || "").toLowerCase().includes(token))) return sqlFrames(params);
  if (params.processes && (params.system_scenario === "cpu_scheduling" || String(params.algorithm || params.kind || engineId || "").toLowerCase().includes("sched") || String(params.algorithm || params.kind || engineId || "").toLowerCase().includes("round_robin"))) return operatingSystemFrames({ ...params, algorithm: params.algorithm || params.kind || engineId });
  if (params.array) return arrayFrames(params);
  return genericFrames(params, widgetId);
}

function challengeFor(params: Params): { prompt: string; choices: string[] } {
  if (typeof params.prediction_prompt === "string" && Array.isArray(params.prediction_options) && params.prediction_options.length >= 2 && params.prediction_options.every((choice: unknown) => typeof choice === "string")) {
    return { prompt: params.prediction_prompt, choices: params.prediction_options };
  }
  const label = String(params.algorithm || params.system_scenario || params.network_scenario || params.problem_type || "this concept").replaceAll("_", " ");
  if (String(params.algorithm).includes("sort")) return { prompt: "Which move protects the algorithm's invariant?", choices: ["Compare the highlighted values before swapping", "Skip the comparison and jump to the final order", "Change two unrelated positions"] };
  if (params.nodes && params.edges) return { prompt: "What should happen when a visited node appears again?", choices: ["Ignore it and keep the frontier bounded", "Visit it forever", "Erase the visited set"] };
  if (params.array_size || params.initial_pointers) return { prompt: "What must you inspect before dereferencing?", choices: ["The address and the pointed-to value", "Only the variable name", "The final output only"] };
  if (params.network_scenario) return { prompt: `What evidence decides the next ${label} transition?`, choices: ["The record state and its timer", "A guessed result without inspecting state", "The color of the card"] };
  if (params.system_scenario) return { prompt: `Which rule should guide the next ${label} action?`, choices: ["The declared scheduling or resource invariant", "Whichever process looks shortest on screen", "A random reset"] };
  if (params.coins) return { prompt: "Which dependency is valid for the next table cell?", choices: ["A smaller already-computed state", "A future cell", "A value copied from the answer key"] };
  return { prompt: "Which action gives the strongest evidence of understanding?", choices: ["Change one input and explain the resulting state", "Read the final label without testing", "Skip the model"] };
}

export default function ConceptSimulation({ params, widgetId, engineId, reducedMotion = false, onEvidence }: ConceptSimulationProps) {
  const [inputValue, setInputValue] = useState(() => Number(params.clock_seconds ?? params.target ?? 0));
  const interactiveParams = useMemo(() => {
    if (params.network_scenario === "dns_ttl_cache") return { ...params, clock_seconds: inputValue };
    if (typeof params.target === "number") return { ...params, target: inputValue };
    return params;
  }, [inputValue, params]);
  const frames = useMemo(() => buildSimulationFrames(interactiveParams, widgetId, engineId), [interactiveParams, widgetId, engineId]);
  const challenge = useMemo(() => challengeFor(params), [params]);
  const [frameIndex, setFrameIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const waitingForPrediction = params.prediction_required === true && selected === null;

  useEffect(() => { setFrameIndex(0); setPlaying(false); setSelected(null); setInputValue(Number(params.clock_seconds ?? params.target ?? 0)); }, [params, widgetId]);
  useEffect(() => {
    if (!playing || waitingForPrediction || frames.length < 2) return;
    const timer = window.setInterval(() => {
      setFrameIndex((current) => {
        if (current >= frames.length - 1) { setPlaying(false); return current; }
        const next = current + 1;
        onEvidence?.({ type: "frame", index: next, label: frames[next].label });
        return next;
      });
    }, reducedMotion ? 1800 : 850);
    return () => window.clearInterval(timer);
  }, [frames, onEvidence, playing, reducedMotion, waitingForPrediction]);

  const frame = frames[Math.min(frameIndex, Math.max(frames.length - 1, 0))] || { label: "No authored frame", detail: "This visual is not available yet.", tone: "rose" as const };
  const tone = frame.tone === "green" ? { bg: palette.greenWash, color: palette.green } : frame.tone === "blue" ? { bg: palette.blueWash, color: palette.blue } : frame.tone === "rose" ? { bg: palette.roseWash, color: palette.rose } : { bg: palette.orangeWash, color: palette.orange };
  const values = frame.values || {};
  const array = Array.isArray((values as any).array) ? (values as any).array : null;
  const variableEntries = params.program && values.variables && typeof values.variables === "object" && !Array.isArray(values.variables)
    ? Object.entries(values.variables as Record<string, unknown>) : [];
  const programOutput = params.program && Array.isArray(values.output) ? values.output : [];

  return (
    <section className="rounded-2xl border border-[#ead9c6] bg-white p-4 sm:p-6" aria-label="Interactive concept simulation">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><p className="text-[10px] font-mono font-bold uppercase tracking-[0.18em]" style={{ color: palette.orange }}>BountyForge · live model</p><h3 className="mt-1 text-base font-bold" style={{ color: palette.ink }}>{frame.label}</h3></div>
        <span className="rounded-full px-2.5 py-1 text-[10px] font-semibold" style={{ background: tone.bg, color: tone.color }}>{engineId ? `Deterministic · ${engineId}` : "Authored state model"}</span>
      </div>
      <p className="mt-3 text-sm leading-6" style={{ color: palette.muted }}>{frame.detail}</p>

      {params.program && <div className="mt-4 grid gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div className="rounded-xl border border-[#dce2e7] bg-[#fbfcfd] p-3" aria-label="Variable state"><p className="text-[10px] font-bold uppercase tracking-widest text-[#52616b]">Named values</p><div className="mt-2 flex flex-wrap gap-2">{variableEntries.length ? variableEntries.map(([name, value]) => <div key={name} className="rounded-lg border border-[#e3c9ae] bg-white px-3 py-2"><span className="block font-mono text-[11px] text-[#6a5b4d]">{name}</span><strong className="font-mono text-sm text-[#252b32]">{asText(value)}</strong></div>) : <span className="text-xs text-[#6a5b4d]">No assignments yet</span>}</div></div>
        <div className="rounded-xl border border-[#dce2e7] bg-[#fbfcfd] p-3" aria-label="Program output"><p className="text-[10px] font-bold uppercase tracking-widest text-[#52616b]">Printed output</p><pre className="mt-2 whitespace-pre-wrap font-mono text-sm text-[#252b32]">{programOutput.length ? programOutput.map(asText).join("\n") : "—"}</pre></div>
      </div>}

      {array ? <div className="mt-4 flex flex-wrap gap-2" aria-label="Current sequence state">{array.map((value: unknown, index: number) => <div key={index} className={`min-w-14 rounded-lg border px-3 py-2 text-center ${frame.highlight?.includes(index) ? "border-[#e87524] bg-[#fff0e3]" : "border-[#dce2e7] bg-[#fbfcfd]"}`}><span className="block text-[10px] text-[#7a6d61]">[{index}]</span><span className="font-mono text-sm font-semibold text-[#252b32]">{asText(value)}</span></div>)}</div> : null}
      {params.network_scenario === "dns_ttl_cache" && <label className="mt-4 block text-xs font-medium text-[#5e5146]">Advance resolver time: <strong>{inputValue}s</strong><input aria-label="Advance resolver time" className="mt-2 w-full accent-[#e87524]" type="range" min="0" max="180" value={inputValue} onChange={(event) => { setInputValue(Number(event.target.value)); setFrameIndex(0); }} /></label>}
      {typeof params.target === "number" && !params.network_scenario && <label className="mt-4 block text-xs font-medium text-[#5e5146]">Change target input: <strong>{inputValue}</strong><input aria-label="Change target input" className="mt-2 w-full accent-[#e87524]" type="range" min="0" max="30" value={inputValue} onChange={(event) => { setInputValue(Number(event.target.value)); setFrameIndex(0); }} /></label>}
      <details className="mt-4 rounded-xl border border-[#ead9c6] bg-[#fffaf4] p-3"><summary className="cursor-pointer text-xs font-semibold text-[#77411f]">Inspect current state</summary><pre className="mt-3 max-h-44 overflow-auto whitespace-pre-wrap text-xs leading-5 text-[#4b5560]">{JSON.stringify(values, null, 2)}</pre></details>
      {waitingForPrediction && <p role="status" className="mt-4 text-xs text-[#77411f]">Choose a prediction below before revealing the execution.</p>}

      <div className="mt-5 flex flex-wrap items-center gap-2" aria-label="Simulation playback controls"><button type="button" disabled={waitingForPrediction} onClick={() => setPlaying((current) => !current)} className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-[#e87524] px-3 text-xs font-bold text-white hover:bg-[#c85f17] disabled:opacity-40">{playing ? <Pause size={14} /> : <Play size={14} />}{playing ? "Pause" : "Play"}</button><button type="button" onClick={() => setFrameIndex((current) => Math.max(0, current - 1))} disabled={frameIndex === 0} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-[#ead9c6] px-3 text-xs font-semibold text-[#6a5b4d] disabled:opacity-40"><ChevronLeft size={14} /> Previous</button><button type="button" onClick={() => setFrameIndex((current) => Math.min(frames.length - 1, current + 1))} disabled={waitingForPrediction || frameIndex >= frames.length - 1} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-[#ead9c6] px-3 text-xs font-semibold text-[#6a5b4d] disabled:opacity-40">Next <ChevronRight size={14} /></button><button type="button" onClick={() => { setFrameIndex(0); setPlaying(false); setSelected(null); }} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-[#ead9c6] px-3 text-xs font-semibold text-[#6a5b4d]"><RotateCcw size={14} /> Reset</button><span className="ml-auto text-[11px] text-[#a58f7d]">Frame {Math.min(frameIndex + 1, frames.length)} / {Math.max(frames.length, 1)}</span></div>

      <div className="mt-5 rounded-xl border border-[#ead9c6] bg-[#fffaf4] p-4"><p className="text-sm font-semibold text-[#252b32]">Challenge · {challenge.prompt}</p><div className="mt-3 grid gap-2">{challenge.choices.map((choice, index) => <button key={choice} type="button" onClick={() => { setSelected(index); onEvidence?.({ type: "challenge", index, label: choice }); }} aria-pressed={selected === index} className={`rounded-lg border px-3 py-3 text-left text-sm ${selected === index ? "border-[#e87524] bg-[#fff0e3] text-[#7a3a0d]" : "border-[#dce2e7] bg-white text-[#4b5560] hover:border-[#e3a46f]"}`}>{choice}</button>)}</div>{selected !== null && <p role="status" className="mt-3 text-xs text-[#6a5b4d]">Your choice is recorded as formative interaction. The trusted assessment path remains server-authoritative.</p>}</div>
    </section>
  );
}
