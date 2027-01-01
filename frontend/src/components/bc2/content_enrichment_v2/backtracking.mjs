// Bounded public teaching computations. No encounter, grading or evidence writes.
function integer(value, min, max) {
  const result = Number(value);
  if (String(value).trim() === "" || !Number.isSafeInteger(result) || result < min || result > max) {
    throw Error(`Use a whole number from ${min} to ${max}.`);
  }
  return result;
}

function recorder() {
  const frames = [];
  return {
    frames,
    emit(title, detail, state, board) {
      if (frames.length >= 500) throw Error("This example exceeds 500 teaching steps. Reduce the input.");
      frames.push({
        title, detail,
        cells: Object.entries(state).map(([label, value]) => ({label, value: String(value), active: false})),
        ...(board ? {board: structuredClone(board)} : {}),
      });
    },
  };
}

function choices(values) {
  if (!String(values).trim()) return [];
  const result = String(values).split(",").map(value => integer(value, -99, 99));
  if (result.length > 5) throw Error("Use at most five values.");
  return result;
}

function decisionTree(input) {
  const n = integer(input.depth, 0, 5);
  const trace = recorder(), path = [], leaves = [];
  function visit(depth) {
    trace.emit("Enter a decision", "The path contains exactly the choices made so far.", {Depth: depth, Path: path.join("") || "empty"});
    if (depth === n) {
      leaves.push(path.join(""));
      trace.emit("Complete leaf", "Every decision has been made. The empty sequence is one leaf when depth is zero.", {Path: path.join("") || "empty", Leaves: leaves.length});
      return;
    }
    for (const bit of [0, 1]) {
      path.push(bit);
      visit(depth + 1);
      path.pop();
      trace.emit("Undo the choice", "Restore the parent path before exploring a sibling.", {Depth: depth, Path: path.join("") || "empty"});
    }
  }
  visit(0);
  return {frames: trace.frames, result: leaves.length};
}

function subsetTree(input) {
  const values = choices(input.values);
  const trace = recorder(), selected = [], results = [];
  function visit(index) {
    trace.emit("Visit prefix", "Each position has an include branch and an exclude branch.", {Index: index, Selected: JSON.stringify(selected)});
    if (index === values.length) {
      results.push([...selected]);
      trace.emit("Record subset", "Copy this selection before later choices mutate the path.", {Subset: JSON.stringify(selected), Count: results.length});
      return;
    }
    visit(index + 1);
    selected.push(values[index]);
    trace.emit("Choose", `Include the value at index ${index}.`, {Index: index, Selected: JSON.stringify(selected)});
    visit(index + 1);
    selected.pop();
    trace.emit("Undo", "Remove only the choice added by this call.", {Index: index, Selected: JSON.stringify(selected)});
  }
  visit(0);
  return {frames: trace.frames, result: results.length};
}

function combinationTree(input) {
  const candidates = choices(input.values);
  if (!candidates.length || candidates.some(value => value <= 0) || new Set(candidates).size !== candidates.length) {
    throw Error("Use distinct positive candidates. Positive values make the remaining sum decrease.");
  }
  candidates.sort((a, b) => a - b);
  const target = integer(input.target, 0, 12);
  const trace = recorder(), selected = [], results = [];
  function visit(start, remaining) {
    trace.emit("Remaining target", "Candidate indices never decrease. A chosen value can be reused.", {Remaining: remaining, Selected: JSON.stringify(selected)});
    if (remaining === 0) {
      results.push([...selected]);
      trace.emit("Record combination", "The chosen values sum to the target.", {Combination: JSON.stringify(selected), Count: results.length});
      return;
    }
    for (let index = start; index < candidates.length; index++) {
      const value = candidates[index];
      if (value > remaining) {
        trace.emit("Prune", "This candidate and all later candidates exceed the remaining target.", {Candidate: value, Remaining: remaining});
        break;
      }
      selected.push(value);
      visit(index, remaining - value);
      selected.pop();
      trace.emit("Undo", "Restore the path before trying the next candidate.", {Remaining: remaining, Selected: JSON.stringify(selected)});
    }
  }
  visit(0, target);
  return {frames: trace.frames, result: results.length};
}

function queenTree(input) {
  const size = integer(input.size, 1, 5);
  const trace = recorder(), columns = [], solutions = [];
  const board = () => ({
    rows: Array.from({length: size}, (_, row) =>
      Array.from({length: size}, (_, col) => columns[row] === col ? "Q" : "·")),
    selected: columns.map((column,row)=>[row,column]),
  });
  function visit(row) {
    if (row === size) {
      solutions.push([...columns]);
      trace.emit("Record solution", "There is one queen in each row and no shared column or diagonal.", {Solutions: solutions.length}, board());
      return;
    }
    for (let col = 0; col < size; col++) {
      const conflict = columns.some((previousCol, previousRow) =>
        previousCol === col || Math.abs(previousCol - col) === row - previousRow);
      if (conflict) {
        trace.emit("Reject square", "An earlier queen attacks this column or diagonal.", {Row: row, Column: col}, {...board(), active: [row, col]});
        continue;
      }
      columns.push(col);
      trace.emit("Place queen", "The placed queens remain mutually non-attacking.", {Row: row, Column: col}, board());
      visit(row + 1);
      columns.pop();
      trace.emit("Remove queen", "Undo this row's queen before trying another column.", {Row: row, Solutions: solutions.length}, board());
    }
  }
  trace.emit("Empty board", "Place one queen per row. Try columns from left to right.", {Size: size}, board());
  visit(0);
  return {frames: trace.frames, result: solutions.length};
}

function wordTree(input) {
  const rows = String(input.board).trim().split("/").map(row => Array.from(row.trim()));
  const word = Array.from(String(input.word).trim());
  if (!word.length || word.length > 6 || rows.length > 3 || !rows[0].length || rows[0].length > 3 ||
      rows.some(row => row.length !== rows[0].length)) {
    throw Error("Use a rectangular board up to 3 × 3, with / between rows, and a word of 1–6 characters.");
  }
  const trace = recorder(), path = [], paths = [];
  const view = () => ({rows, path});
  function visit(row, col, index) {
    if (row < 0 || col < 0 || row >= rows.length || col >= rows[0].length) return;
    if (path.some(([r, c]) => r === row && c === col)) return;
    if (rows[row][col] !== word[index]) return;
    path.push([row, col]);
    trace.emit("Choose matching cell", "Move horizontally or vertically. Each cell is used once in this path.", {Matched: word.slice(0, index + 1).join(""), Paths: paths.length}, view());
    if (index === word.length - 1) {
      paths.push(path.map(cell => [...cell]));
      trace.emit("Record path", "Every character has a distinct matching cell.", {Paths: paths.length}, view());
    } else {
      for (const [dr, dc] of [[0, 1], [1, 0], [0, -1], [-1, 0]]) visit(row + dr, col + dc, index + 1);
    }
    path.pop();
    trace.emit("Unvisit cell", "Make this cell available to sibling paths.", {Matched: word.slice(0, index).join("") || "empty", Paths: paths.length}, view());
  }
  trace.emit("Search board", "Try each cell as a starting position. Matching is case-sensitive.", {Word: word.join("")}, view());
  for (let row = 0; row < rows.length; row++) {
    for (let col = 0; col < rows[0].length; col++) visit(row, col, 0);
  }
  return {frames: trace.frames, result: paths.length};
}

export const backtracking = {decisionTree, subsetTree, combinationTree, queenTree, wordTree};
