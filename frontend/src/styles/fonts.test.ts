// @vitest-environment node
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const stylesPath = fileURLToPath(new URL("./global.css", import.meta.url));
const resetPath = fileURLToPath(new URL("./reset.css", import.meta.url));
const assetRoot = fileURLToPath(new URL("../assets/fonts/", import.meta.url));
const source = readFileSync(stylesPath, "utf8");
const reset = readFileSync(resetPath, "utf8");

it("self-hosts the approved font families without runtime provider requests", () => {
  for (const font of ["Fraunces-Variable-latin.woff2", "Fraunces-Variable-latin-ext.woff2", "SchibstedGrotesk-Variable-latin.woff2", "SchibstedGrotesk-Variable-latin-ext.woff2"]) {
    expect(source).toContain(font);
    expect(existsSync(`${assetRoot}${font}`)).toBe(true);
  }
  expect(source).toContain('font-display: swap');
  expect(source).not.toMatch(/fonts\.(googleapis|gstatic)\.com/i);
});

it("keeps the Persimmon focus ring and reduced-motion safeguards", () => {
  expect(reset).toContain("outline: 2px solid var(--ct-color-focus)");
  expect(reset).toContain("outline-offset: 2px");
  expect(source).toContain("prefers-reduced-motion: reduce");
});
