import createClient from "openapi-fetch";
import type { paths } from "./schema";

/** An empty VITE_API_URL means that the API shares the address of the web (compose.demo.yaml). */
export const baseUrl = import.meta.env.VITE_API_URL === "" ? window.location.origin : import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export function createApiClient(token?: string) {
  return createClient<paths>({
    baseUrl,
    headers: token ? { Authorization: `Bearer ${token}` } : undefined
  });
}
