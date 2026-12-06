import { describe, it, expect } from "vitest";
import config from "../../../../tailwind.config.js";

function luminance(hex) {
  const channels = hex.slice(1).match(/.{2}/g).map(c => parseInt(c, 16) / 255);
  return channels.map(c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
    .reduce((sum, c, i) => sum + c * [0.2126, 0.7152, 0.0722][i], 0);
}

function contrast(a, b) {
  const pair = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (pair[0] + 0.05) / (pair[1] + 0.05);
}

describe("placement light palette", () => {
  const c = config.theme.extend.colors;
  for (const name of ["primary", "secondary", "muted", "dim"]) {
    for (const bg of [c.canvas.DEFAULT, c.surface.DEFAULT, c.surface["2"]]) {
      it(name + " text on " + bg + " reaches 4.5:1", () => {
        expect(contrast(c.text[name], bg)).toBeGreaterThanOrEqual(4.5);
      });
    }
  }
  for (const [name, bg] of Object.entries({primary: c.primary.DEFAULT, sky: c.brand.sky, jade: c.brand.primary})) {
    it(name + " white button label reaches 4.5:1", () => {
      expect(contrast("#FFFFFF", bg)).toBeGreaterThanOrEqual(4.5);
    });
  }
});
