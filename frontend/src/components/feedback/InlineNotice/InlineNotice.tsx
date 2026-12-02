import type { ReactNode } from "react";
import { Icon } from "../../ui/Icon/Icon";
import styles from "./InlineNotice.module.css";

type NoticeTone = "info" | "success" | "warning" | "error";
const labels: Record<NoticeTone, string> = { info: "Información", success: "Correcto", warning: "Aviso", error: "Error" };

interface InlineNoticeProps { children: ReactNode; tone?: NoticeTone; }

export function InlineNotice({ children, tone = "info" }: InlineNoticeProps) {
  const isError = tone === "error";
  const icon = tone === "success" ? "checkCircle" : tone === "error" || tone === "warning" ? "alert" : "info";
  return <div aria-live={isError ? "assertive" : "polite"} className={[styles.notice, styles[tone]].join(" ")} role={isError ? "alert" : "status"}><Icon className={styles.icon} name={icon} /><div><strong>{labels[tone]}: </strong>{children}</div></div>;
}
