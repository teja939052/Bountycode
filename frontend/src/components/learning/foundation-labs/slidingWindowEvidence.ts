import type { EvidenceTrace } from "./EvidenceTraceRenderer";
import type { Frame } from "./contracts";

export const SLIDING_WINDOW_VALUES = [2, 1, 5, 1, 3, 2] as const;

function cellsFor(windowStart: number, windowEnd: number, best = false) {
  return SLIDING_WINDOW_VALUES.map((value, index) => ({
    label: `index ${index}`,
    value: String(value),
    status: best && index >= windowStart && index <= windowEnd
      ? "match" as const
      : index >= windowStart && index <= windowEnd
        ? "active" as const
        : index < windowStart
          ? "checked" as const
          : "idle" as const,
  }));
}

export function maxFixedWindow(values: readonly number[], windowSize: number) {
  if (!Number.isInteger(windowSize) || windowSize < 1 || windowSize > values.length) {
    throw new RangeError("windowSize must be between 1 and the number of values");
  }

  let sum = values.slice(0, windowSize).reduce((total, value) => total + value, 0);
  let best = { sum, start: 0 };
  for (let start = 1; start <= values.length - windowSize; start += 1) {
    sum = sum - values[start - 1] + values[start + windowSize - 1];
    if (sum > best.sum) best = { sum, start };
  }
  return best;
}

export function slidingWindowFrames(windowSize: number): EvidenceTrace["frames"] {
  const best = maxFixedWindow(SLIDING_WINDOW_VALUES, windowSize);
  const frames: Frame[] = [];
  let sum = 0;
  let bestSoFar = -Infinity;

  for (let start = 0; start <= SLIDING_WINDOW_VALUES.length - windowSize; start += 1) {
    if (start === 0) {
      sum = SLIDING_WINDOW_VALUES.slice(0, windowSize).reduce((total, value) => total + value, 0);
    } else {
      sum = sum - SLIDING_WINDOW_VALUES[start - 1] + SLIDING_WINDOW_VALUES[start + windowSize - 1];
    }
    bestSoFar = Math.max(bestSoFar, sum);
    frames.push({
      title: start === 0 ? "Build the first window" : `Slide to indices ${start} to ${start + windowSize - 1}`,
      narration: start === 0
        ? `Add the first ${windowSize} values to create the initial window sum.`
        : `Subtract the outgoing value at index ${start - 1}, then add the incoming value at index ${start + windowSize - 1}.`,
      cells: cellsFor(start, start + windowSize - 1, start === best.start),
      output: `window [${start}..${start + windowSize - 1}] · sum = ${sum} · best = ${bestSoFar}`,
    });
  }

  return frames.map((frame, index) => index === frames.length - 1
    ? { ...frame, output: `maximum sum = ${best.sum} · winning window [${best.start}..${best.start + windowSize - 1}]` }
    : frame);
}

/**
 * Authored reference trace for the fixed-size maximum-sum window pattern.
 *
 * The frames are intentionally immutable and deterministic. They explain the
 * algorithm without claiming to be a student's runtime or a scored result.
 */
export const slidingWindowMaxSumTrace: EvidenceTrace = {
  id: "dsa-sliding-window-max-sum-reference",
  title: "Slide one fixed window, keep the best sum",
  subject: "array",
  evidence: {
    kind: "reference",
    source: "authored BountyForge lesson trace: dsa.sliding_window.max_sum.01",
    note: "Deterministic reference execution for [2, 1, 5, 1, 3, 2] with window size 3; it is formative and not a scored submission.",
  },
  frames: [
    {
      title: "Recognize the fixed window",
      narration: "We must inspect every consecutive group of three values. The window size stays three while its left and right edges move together.",
      cells: cellsFor(0, -1),
    },
    {
      title: "Sum indices 0 to 2",
      narration: "The first window is 2 + 1 + 5 = 8. Store 8 as the best sum before sliding.",
      cells: cellsFor(0, 2),
      output: "window [0..2] · sum = 8 · best = 8",
    },
    {
      title: "Slide one position",
      narration: "Remove the value leaving on the left, 2, and add the value entering on the right, 1. The next sum is 8 - 2 + 1 = 7.",
      cells: cellsFor(1, 3),
      output: "window [1..3] · sum = 7 · best = 8",
    },
    {
      title: "Find a better window",
      narration: "Slide again: 7 - 1 + 3 = 9. This is larger than 8, so update best to 9.",
      cells: cellsFor(2, 4),
      output: "window [2..4] · sum = 9 · best = 9",
    },
    {
      title: "Finish and keep the maximum",
      narration: "The last window gives 9 - 5 + 2 = 6. No later window beats 9, so the maximum sum is 9.",
      cells: cellsFor(2, 4, true),
      output: "maximum sum = 9 · winning window [2..4]",
    },
  ],
};
