import { describe, expect, it } from "vitest";
import {
  DEFAULT_THEME,
  THEME_CSS_VARS,
  THEME_MODES,
} from "../../../store/themeStore";

function luminance(hex) {
  const channels = hex.slice(1).match(/.{2}/g).map((channel) => parseInt(channel, 16) / 255);
  return channels
    .map((channel) => channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4)
    .reduce((sum, channel, index) => sum + channel * [0.2126, 0.7152, 0.0722][index], 0);
}

function contrast(foreground, background) {
  const pair = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return (pair[0] + 0.05) / (pair[1] + 0.05);
}

function hexToken(vars, name) {
  const value = vars[name];
  expect(value, `${name} must be an opaque canonical learner token`).toMatch(/^#[0-9A-F]{6}$/i);
  return value;
}

function lightSurfaces(vars) {
  return [
    ["canvas", hexToken(vars, "--bc-canvas")],
    ["workspace", hexToken(vars, "--bc-workspace")],
    ["muted surface", hexToken(vars, "--bc-surface-muted")],
  ];
}

function blendBrandSoftOnWorkspace(vars) {
  const [red, green, blue] = vars["--bc-brand-rgb"].split(" ").map(Number);
  const background = vars["--bc-workspace"].slice(1).match(/.{2}/g).map((channel) => parseInt(channel, 16));
  const alpha = 0.12;
  return `#${[red, green, blue].map((channel, index) => Math.round(channel * alpha + background[index] * (1 - alpha)).toString(16).padStart(2, "0")).join("")}`;
}

describe("canonical learner palette contrast", () => {
  const textRoles = {
    "key concept ink": "--bc-ink",
    "key concept secondary": "--bc-ink-secondary",
    "key concept muted": "--bc-ink-muted",
    "mastery feedback": "--bc-mastery",
    "warning feedback": "--bc-warning",
    "error feedback": "--bc-error",
    "information feedback": "--bc-info",
  };

  for (const mode of THEME_MODES) {
    const vars = THEME_CSS_VARS[mode];

    for (const [role, token] of Object.entries(textRoles)) {
      for (const [surface, background] of lightSurfaces(vars)) {
        it(`${mode} ${role} on ${surface} reaches 4.5:1`, () => {
          expect(contrast(hexToken(vars, token), background)).toBeGreaterThanOrEqual(4.5);
        });
      }
    }

    it(`${mode} controls keep white labels on brand and hover fills`, () => {
      expect(contrast("#FFFFFF", hexToken(vars, "--bc-brand"))).toBeGreaterThanOrEqual(4.5);
      expect(contrast("#FFFFFF", hexToken(vars, "--bc-brand-hover"))).toBeGreaterThanOrEqual(4.5);
    });

    it(`${mode} controls keep the brand outline text readable`, () => {
      for (const [, background] of lightSurfaces(vars)) {
        expect(contrast(hexToken(vars, "--bc-brand"), background)).toBeGreaterThanOrEqual(4.5);
      }
    });

    it(`${mode} repair guidance keeps ink readable on the brand-soft surface`, () => {
      expect(contrast(hexToken(vars, "--bc-ink"), blendBrandSoftOnWorkspace(vars))).toBeGreaterThanOrEqual(4.5);
    });

    it(`${mode} keeps compiler surfaces dark and high-contrast`, () => {
      expect(vars["--bc-editor-bg"]).toBe("#111827");
      expect(vars["--bc-editor-panel"]).toBe("#1F2937");
      expect(vars["--bc-editor-border"]).toBe("#374151");
      expect(vars["--bc-editor-ink"]).toBe("#F9FAFB");
      expect(contrast(vars["--bc-editor-ink"], vars["--bc-editor-bg"])).toBeGreaterThanOrEqual(4.5);
    });
  }

  it("uses the orange learner tokens as the default light theme", () => {
    expect(DEFAULT_THEME).toBe("orange");
    expect(THEME_CSS_VARS[DEFAULT_THEME]["--bc-brand"]).toBe("#B7470B");
    expect(THEME_CSS_VARS[DEFAULT_THEME]["--bc-canvas"]).toBe("#FAF8F4");
  });

  it("covers the independent-assessment feedback and repair states", () => {
    const states = [
      ["independent evidence label", "#047857", "#FAF8F4"],
      ["assessment feedback", "#065F46", "#ECFDF5"],
      ["assessment error", "#991B1B", "#FEF2F2"],
      ["assessment repair copy", "#334155", "#ECFDF5"],
      ["assessment repair control", "#FFFFFF", "#065F46"],
    ];
    for (const [state, foreground, background] of states) {
      expect(contrast(foreground, background), state).toBeGreaterThanOrEqual(4.5);
    }
  });
});
