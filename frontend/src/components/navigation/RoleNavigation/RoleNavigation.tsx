import { NavLink } from "react-router-dom";
import { Icon } from "../../ui/Icon/Icon";
import styles from "./RoleNavigation.module.css";

interface RoleNavigationProps { role: "teacher" | "student"; }

// Only routes that exist: each role reaches its class list and the teacher also the upload.
const roleContent = {
  teacher: { label: "Espacio docente", items: [{ label: "Mis clases", to: "/classes", icon: "document" }, { label: "Subir grabación", to: "/upload", icon: "upload" }] },
  student: { label: "Espacio del alumnado", items: [{ label: "Mis clases", to: "/", icon: "document" }] }
} as const;

export function RoleNavigation({ role }: RoleNavigationProps) {
  const { label, items } = roleContent[role];

  return <nav aria-label="Navegación principal" className={styles.navigation}>
    <p className={styles.title}>{label}</p>
    {items.length > 0 && <ul className={styles.list}>{items.map((item) => <li key={item.to}><NavLink className={({ isActive }) => isActive ? styles.active : styles.link} end to={item.to}><Icon name={item.icon} />{item.label}</NavLink></li>)}</ul>}
  </nav>;
}
