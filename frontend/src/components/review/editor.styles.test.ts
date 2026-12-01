// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const styles = readFileSync(fileURLToPath(new URL("./editor.module.css", import.meta.url)), "utf8");

it("lets the editor fields shrink and wrap instead of overflowing on a phone", () => {
  expect(styles).toContain(".field { display: grid; flex: 1 1 14rem; gap: var(--ct-space-1); min-width: 0; }");
  expect(styles).toContain(".row { align-items: end; display: flex; flex-wrap: wrap;");
  expect(styles).toMatch(/\.field textarea, \.field select \{[^}]*width: 100%/);
  expect(styles).toMatch(/\.field textarea, \.field select \{[^}]*min-height: 2\.75rem/);
});
