/** Explicitly enables synthetic visual examples; it never changes API behavior. */
export const demoContentEnabled = import.meta.env.VITE_DEMO_CONTENT === "true";

export function isDemoContentEnabled() {
  return import.meta.env.VITE_DEMO_CONTENT === "true";
}

/** The worker returns the same synthetic result for every audio (compose.demo.yaml). */
export function isProcessingSimulated() {
  return import.meta.env.VITE_SIMULATED_PROCESSING === "true";
}
