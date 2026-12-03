/** Explicitly enables synthetic visual examples; it never changes API behavior. */
export const demoContentEnabled = import.meta.env.VITE_DEMO_CONTENT === "true";

export function isDemoContentEnabled() {
  return import.meta.env.VITE_DEMO_CONTENT === "true";
}
