import { describe, expect, it } from 'vitest';
import { safeReturnTo } from '../utils/returnTo';
import { demos } from '../components/learning/foundation-labs/registry';
import { initialValues, updateControl, LANGUAGES } from '../components/learning/foundation-labs/contracts';

// Deterministic synthetic inputs. No network, accounts, or production data.
const seed = Number(process.env.BOUNTYOPS_SEED ?? '20261211');
const cases = Number(process.env.BOUNTYOPS_CASES ?? '64');
if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff || !Number.isInteger(cases) || cases < 8 || cases > 256) {
  throw new Error('Invalid discovery seed or case count');
}
function randomFor(label: string) {
  let state = seed >>> 0;
  for (const ch of label) state = Math.imul(state ^ ch.charCodeAt(0), 16777619) >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 0x100000000;
  };
}
const origin = 'https://bountycode.invalid';
function localDestination(input: unknown) {
  const result = safeReturnTo(input);
  const label = `seed=${seed} input=${JSON.stringify(input)} output=${JSON.stringify(result)}`;
  expect(result.startsWith('/') && !result.startsWith('//'), label).toBe(true);
  expect(new URL(result, origin).origin, label).toBe(origin);
  expect(safeReturnTo(result), label).toBe(result);
}

describe('BountyOps generated redirect properties', () => {
  it('rejects or safely normalizes ambiguous paths', () => {
    const segments = ['a', 'a/b', '.', '..', '%2e', '%2e%2e', 'lesson'];
    const suffixes = ['//example.invalid', '/dashboard', '/login', '/api/v1', '/%2fexample.invalid'];
    for (const segment of segments) for (const suffix of suffixes) {
      localDestination(`/${segment}/..${suffix}`);
    }
  });
  it('keeps generated inputs local and idempotent', () => {
    const rng = randomFor('redirect');
    const pieces = ['a', 'lesson', '.', '..', '%2e', '%2e%2e', '', 'login', '%2f', '\\', 'é', '%5c'];
    for (let i = 0; i < cases; i++) {
      const path = '/' + Array.from({length: 1 + Math.floor(rng() * 6)}, () => pieces[Math.floor(rng() * pieces.length)]).join('/');
      localDestination(path + (i % 2 ? '?q=synthetic#step' : ''));
    }
    for (const value of [null, undefined, 0, {}, [], true, 'https://example.invalid', '//example.invalid', '/\u0000x']) localDestination(value);
  });
  it('preserves ordinary local destinations', () => {
    for (let i = 0; i < cases; i++) {
      const path = `/lessons/synthetic-${i}?step=${i}#practice`;
      expect(safeReturnTo(path)).toBe(path);
    }
  });
});

describe('BountyOps generated learning-control sequences', () => {
  it('has a nonempty authored registry', () => expect(Object.keys(demos).length).toBeGreaterThan(0));
  for (const demo of Object.values(demos)) {
    it(`preserves bounded state and renderability: ${demo.id}`, () => {
      const rng = randomFor(demo.id);
      let values = initialValues(demo);
      const controls = demo.controls;
      const label = (step: number, input: number, key: string) => `seed=${seed} demo=${demo.id} step=${step} key=${key} input=${String(input)} state=${JSON.stringify(values)}`;
      for (const c of controls) {
        expect(Number.isFinite(values[c.key]), demo.id).toBe(true);
        expect(values[c.key], demo.id).toBeGreaterThanOrEqual(c.min);
        expect(values[c.key], demo.id).toBeLessThanOrEqual(c.max);
      }
      for (let i = 0; i < cases && controls.length; i++) {
        const c = controls[i < controls.length * 6 ? Math.floor(i / 6) : Math.floor(rng() * controls.length)];
        const inputs = [c.min, c.max, c.min - 100, c.max + 100, NaN, Infinity];
        const input = i < controls.length * 6 ? inputs[i % 6] : c.min + (rng() * 3 - 1) * (c.max - c.min || 1);
        const before = {...values};
        const context = label(i, input, c.key);
        const next = updateControl(demo, values, c.key, input);
        expect(values, context).toEqual(before);
        if (!Number.isFinite(input)) expect(next, context).toEqual(before);
        for (const other of controls) {
          expect(Number.isFinite(next[other.key]), context).toBe(true);
          expect(next[other.key], context).toBeGreaterThanOrEqual(other.min);
          expect(next[other.key], context).toBeLessThanOrEqual(other.max);
          if (other.key !== c.key) expect(next[other.key], context).toBe(before[other.key]);
        }
        values = next;
        // Bounded number of trace/code evaluations, including accumulated state.
        if (i % 8 === 0 || i === cases - 1) {
          const snapshot = {...values};
          const frames = demo.trace(values);
          expect(Array.isArray(frames) && frames.length > 0, context).toBe(true);
          expect(values, context).toEqual(snapshot);
          expect(demo.trace({...snapshot}), context).toEqual(frames);
          if (demo.code) for (const language of LANGUAGES) {
            expect(demo.code({...snapshot}, language).trim().length, context).toBeGreaterThan(0);
          }
        }
      }
    });
  }
});
