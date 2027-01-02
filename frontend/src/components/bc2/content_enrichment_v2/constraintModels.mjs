// Bounded formative reasoning leaf operations for the existing runLab player.
// The rows are actual candidates under the stated constraints, not grade evidence.
const PEOPLE = ['A', 'B', 'C'];
function integer(raw, label, min, max) {
  if (typeof raw !== 'string' && typeof raw !== 'number') throw Error(`Enter ${label}.`);
  if (!/^[+-]?\d+$/.test(String(raw).trim())) throw Error(`Enter ${label} as a whole number.`);
  const n = Number(raw);
  if (!Number.isSafeInteger(n) || n < min || n > max) throw Error(`${label} must be between ${min} and ${max}.`);
  return n;
}
function choice(raw, label, choices) {
  if (!choices.includes(raw)) throw Error(`Choose ${label}: ${choices.join(', ')}.`);
  return raw;
}
function orderClue(raw, label, position) {
  if (typeof raw !== 'string') throw Error(`Enter ${label}.`);
  if (!raw.trim()) return null;
  const match = raw.trim().match(position ? /^([ABC]):([123])$/ : /^([ABC]):([ABC])$/);
  if (!match || (!position && match[1] === match[2])) {
    throw Error(position ? `Use ${label} in person:slot format, such as C:2.` : 'Use two different people in before:after format, such as A:B.');
  }
  return [match[1], position ? Number(match[2]) : match[2]];
}
function table(title, detail, stage, headers, rows, rowIds, cells = []) {
  return { title, detail, stage, headers, rows, rowIds, cells };
}
function countDetail(n) {
  return n === 0 ? 'No feasible assignment: the clues are inconsistent.'
    : n === 1 ? 'Exactly one feasible assignment remains.'
      : `${n} feasible assignments remain. Two different survivors disprove uniqueness.`;
}
function ordering(input) {
  const before = orderClue(input.before, 'precedence clue', false);
  const forbidden = orderClue(input.forbidden, 'forbidden slot', true);
  const required = orderClue(input.required, 'required slot', true);
  const candidates = PEOPLE.flatMap(a => PEOPLE.filter(b => b !== a).map(b => [a, b, PEOPLE.find(c => c !== a && c !== b)]));
  const clueList = [];
  if (before) clueList.push({text: `${before[0]} before ${before[1]}`, accept: c => c.indexOf(before[0]) < c.indexOf(before[1])});
  if (forbidden) clueList.push({text: `${forbidden[0]} not in slot ${forbidden[1]}`, accept: c => c[forbidden[1] - 1] !== forbidden[0]});
  if (required) clueList.push({text: `${required[0]} in slot ${required[1]}`, accept: c => c[required[1] - 1] === required[0]});
  const rejected = new Map();
  const snapshot = (title, detail, stage) => table(title, detail, stage,
    ['Slot 1', 'Slot 2', 'Slot 3', 'Constraint state'],
    candidates.map(c => [...c, rejected.has(c.join('')) ? `Eliminated: ${rejected.get(c.join(''))}` : 'Still feasible']),
    candidates.map(c => c.join('')),
    [{label:'Remaining orders',value:String(candidates.length - rejected.size),active:true}]);
  const frames = [snapshot('List the possible orders','Each person occupies exactly one of three slots. No clue has been applied yet.','candidates')];
  for (const clue of clueList) {
    for (const c of candidates) if (!rejected.has(c.join('')) && !clue.accept(c)) rejected.set(c.join(''), clue.text);
    frames.push(snapshot(`Apply: ${clue.text}`, 'Eliminate only orders that violate this clue. A rejected order stays rejected.', 'eliminate'));
  }
  const survivors = candidates.filter(c => !rejected.has(c.join('')));
  const witness = survivors.slice(0,2).map(c => c.join(' ')).join(' and ');
  frames.push(snapshot('Check uniqueness', countDetail(survivors.length) + (witness ? ` Surviving order(s): ${witness}.` : ''), 'conclusion'));
  return {frames, result: survivors.length};
}
function squareDomain(input) {
  const rhs = integer(input.rhs, 'right-hand side', -10000, 10000);
  const domain = choice(input.domain, 'integer domain', ['all', 'positive', 'nonnegative', 'negative', 'nonpositive']);
  const root = Math.sqrt(rhs);
  const roots = Number.isInteger(root) ? (root === 0 ? [0] : [-root, root]) : [];
  const accept = x => domain === 'all' || (domain === 'positive' && x > 0) ||
    (domain === 'nonnegative' && x >= 0) || (domain === 'negative' && x < 0) || (domain === 'nonpositive' && x <= 0);
  const allowed = roots.filter(accept);
  const rows = roots.map(x => [x, x*x, 'Satisfies equation']);
  const ids = roots.map(String);
  const frames = [
    table('Separate equation from domain', `First solve x² = ${rhs} over the integers; the requested domain will be applied separately.`, 'equation',
      ['Candidate x','x²','Equation check'], rows, ids),
    table('Restrict the candidates', `Domain: ${domain} integers. Only roots that also meet the domain restriction survive.`, 'domain',
      ['Candidate x','x²','Domain check'], roots.map(x => [x,x*x,accept(x) ? 'Allowed' : 'Excluded']), ids),
    table('Decide sufficiency', allowed.length === 0 ? 'No integer value satisfies both givens; inconsistency is not a unique answer.'
      : allowed.length === 1 ? `Only x = ${allowed[0]} satisfies both givens.`
      : `Both ${allowed.join(' and ')} satisfy the givens, so x is not uniquely determined.`, 'conclusion',
      ['Permitted x','Verified square'], allowed.map(x => [x,x*x]), allowed.map(String))
  ];
  return {frames, result: allowed};
}
function pairAssignments(input) {
  const size = integer(input.size, 'domain upper bound', 1, 6);
  const condition = choice(input.condition, 'relationship', ['distinct','same','any']);
  const candidates = Array.from({length:size}, (_,a) => Array.from({length:size}, (_,b) => [a+1,b+1])).flat();
  const accept = ([a,b]) => condition === 'any' || (condition === 'distinct' ? a !== b : a === b);
  const ids = candidates.map(([a,b]) => `${a}:${b}`);
  const survivors = candidates.filter(accept);
  const headers = ['A','B','Constraint state'];
  const frames = [
    table('Build the Cartesian product', `Each variable can take any integer from 1 through ${size}. Ordered pairs distinguish A from B.`, 'candidates',
      headers, candidates.map(c => [...c,'Candidate']), ids),
    table('Apply the relationship', `Filter pairs using the explicit relationship: ${condition}. Do not remove a pair simply because its reversed order was already considered.`, 'eliminate',
      headers, candidates.map(c => [...c,accept(c)?'Allowed':'Eliminated']), ids),
    table('Count the survivors', countDetail(survivors.length), 'conclusion',
      headers, survivors.map(c => [...c,'Allowed']), survivors.map(([a,b]) => `${a}:${b}`))
  ];
  return {frames, result: survivors.length};
}
export const constraintModels = {orderingUniqueness:ordering, squareDomainSufficiency:squareDomain, pairAssignments};
