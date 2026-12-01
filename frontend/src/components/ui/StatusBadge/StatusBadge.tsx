import type { ReactNode } from "react";
import styles from "./StatusBadge.module.css";

type StatusTone = "success" | "warning" | "danger" | "info";
const symbols: Record<StatusTone, string> = { success: "✓", warning: "!", danger: "!", info: "i" };

/** `announce={false}` for static badges, such as those of a list, which must not become live regions. */
interface StatusBadgeProps { announce?: boolean; children: ReactNode; tone?: StatusTone; }

export function StatusBadge({ announce = true, children, tone = "info" }: StatusBadgeProps) {
  return <span className={[styles.badge, styles[tone]].join(" ")} role={announce ? "status" : undefined}><span aria-hidden="true">{symbols[tone]}</span>{children}</span>;
}
