import type { ReactNode } from "react";
import { demoContentEnabled } from "../../demo";
import { Icon } from "../ui/Icon/Icon";
import styles from "./DemoSurface.module.css";

interface DemoSurfaceProps {
  children: ReactNode;
  label: string;
}

/** Decorative future surface: deliberately not interactive and never fetches data. */
export function DemoSurface({ children, label }: DemoSurfaceProps) {
  return <section aria-label={`${label}: funcionalidad futura demostrativa`} className={styles.surface}>
    <span className={styles.marker}><span aria-hidden="true" /> <span className="sr-only">Funcionalidad futura demostrativa</span></span>
    {children}
  </section>;
}

export function DemoRibbon({ fullWidth = false }: { fullWidth?: boolean }) {
  return <p className={[styles.ribbon, fullWidth ? styles.fullWidth : ""].filter(Boolean).join(" ")}><Icon name="info" /> {demoContentEnabled ? "Vista demostrativa con datos sintéticos. Los puntos terracota indican integraciones futuras." : "Los puntos terracota indican integraciones futuras no disponibles en esta versión."}</p>;
}

export function FutureLabel({ children = "Próximamente" }: { children?: ReactNode }) {
  return <span className={styles.futureLabel}><span aria-hidden="true" />{children}</span>;
}
