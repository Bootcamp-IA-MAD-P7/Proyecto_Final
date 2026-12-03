// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const styles = readFileSync(fileURLToPath(new URL("./ClassList.module.css", import.meta.url)), "utf8");
const reset = readFileSync(fileURLToPath(new URL("../../../styles/reset.css", import.meta.url)), "utf8");

it("reorganizes the library rows and controls on phones and keeps long identifiers inside the card", () => {
  expect(styles).toContain("grid-template-columns: auto minmax(11rem, 1.5fr) minmax(7rem, .75fr) minmax(8rem, .8fr) auto");
  expect(styles).toContain("@media (max-width: 44rem) { .toolbar, .controls { align-items: stretch; flex-direction: column; }");
  expect(styles).toContain(".item { align-items: start; grid-template-columns: auto minmax(0, 1fr); }");
  expect(styles).toContain("overflow-wrap: anywhere");
  expect(styles).toContain("min-width: 0");
});

it("gives each class action a touch target and a visible keyboard focus", () => {
  expect(styles).toMatch(/\.action \{[^}]*min-height: 2\.75rem/);
  expect(reset).toContain("a:focus-visible, button:focus-visible");
});
