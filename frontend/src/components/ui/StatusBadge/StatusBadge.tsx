import type { ReactNode } from "react";
import { Icon } from "../Icon/Icon";
import styles from "./StatusBadge.module.css";

type StatusTone = "success" | "warning" | "danger" | "info";
const icons: Record<StatusTone, "alert" | "checkCircle" | "info"> = { success: "checkCircle", warning: "alert", danger: "alert", info: "info" };

/** `announce={false}` for static badges, such as those of a list, which must not become live regions. */
interface StatusBadgeProps { announce?: boolean; children: ReactNode; compact?: boolean; className?: string; tone?: StatusTone; }

export function StatusBadge({ announce = true, children, className, compact = false, tone = "info" }: StatusBadgeProps) {
  return <span className={[styles.badge, styles[tone], compact && styles.compact, className].filter(Boolean).join(" ")} role={announce ? "status" : undefined}><Icon className={styles.icon} name={icons[tone]} />{children}</span>;
}
