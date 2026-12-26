const { FlatCompat } = require("@eslint/eslintrc");
const js = require("@eslint/js");
const globals = require("globals");

// Keep the repository's existing rules as the source of truth while ESLint 9
// migrates this frontend from .eslintrc.cjs to flat config. This compatibility
// layer makes the lint gate executable; it intentionally does not downgrade or
// silence existing findings.
const compat = new FlatCompat({
  baseDirectory: __dirname,
  recommendedConfig: js.configs.recommended,
});

module.exports = [
  { ignores: ["dist/**", "node_modules/**", "bundle-report.html"] },
  {
    files: ["src/**/*.{ts,tsx}"],
    languageOptions: {
      globals: {
        ...globals.browser,
        ...globals.es2021,
      },
    },
  },
  ...compat.config(require("./.eslintrc.cjs")),
];
