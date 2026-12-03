import { NavLink } from "react-router-dom";
import { Icon } from "../../ui/Icon/Icon";
import styles from "./RoleNavigation.module.css";

interface RoleNavigationProps { role: "teacher" | "student"; }

type IconName = Parameters<typeof Icon>[0]["name"];
type NavigationItem = { label: string; icon: IconName; to?: string; future?: boolean; badge?: string; separatorBefore?: boolean };

const roleContent: Record<RoleNavigationProps["role"], { label: string; items: NavigationItem[] }> = {
  teacher: { label: "Espacio docente", items: [
    { label: "Inicio", to: "/", icon: "home" },
    { label: "Calendario", icon: "calendar", future: true },
    { label: "Mis clases", to: "/classes", icon: "document" },
    { label: "Revisión pendiente", icon: "check", future: true, badge: "3" },
    { label: "Grupos y alumnado", icon: "group", future: true, separatorBefore: true },
    { label: "Recursos", icon: "resource", future: true },
    { label: "Subir grabación", to: "/upload", icon: "upload" }
  ] },
  student: { label: "Espacio de aprendizaje", items: [
    { label: "Inicio", to: "/", icon: "home" },
    { label: "Mi agenda", icon: "calendar", future: true },
    { label: "Mi aprendizaje", icon: "book", future: true },
    { label: "Mis clases", to: "/classes", icon: "document" },
    { label: "Recursos", icon: "resource", future: true }
  ] }
} as const;

export function RoleNavigation({ role }: RoleNavigationProps) {
  const { label, items } = roleContent[role];

  return <nav aria-label="Navegación principal" className={styles.navigation}>
    <p className={styles.title}>{label}</p>
    <ul className={styles.list}>{items.map((item) => <li className={item.separatorBefore ? styles.withSeparator : undefined} key={item.label}>{item.to
      ? <NavLink className={({ isActive }) => isActive ? styles.active : styles.link} end={item.to === "/"} to={item.to}><Icon name={item.icon} />{item.label}</NavLink>
      : <span aria-label={`${item.label}: funcionalidad futura demostrativa`} className={styles.future}><Icon name={item.icon} />{item.label}<span className={styles.dot} aria-hidden="true" />{item.badge && <span className={styles.badge}>{item.badge}</span>}</span>
    }</li>)}</ul>
  </nav>;
}
