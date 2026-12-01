// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const styles = readFileSync(fileURLToPath(new URL("./ClassList.module.css", import.meta.url)), "utf8");
const reset = readFileSync(fileURLToPath(new URL("../../../styles/reset.css", import.meta.url)), "utf8");

it("stacks each class and its action on phones and keeps long identifiers inside the card", () => {
  expect(styles).toContain("grid-template-columns: minmax(0, 1fr) auto");
  expect(styles).toContain("@media (max-width: 44rem) { .item { grid-template-columns: 1fr; }");
  expect(styles).toContain("overflow-wrap: anywhere");
  expect(styles).toContain("min-width: 0");
});

it("gives each class action a touch target and a visible keyboard focus", () => {
  expect(styles).toMatch(/\.action \{[^}]*min-height: 2\.75rem/);
  expect(reset).toContain("a:focus-visible, button:focus-visible");
});
