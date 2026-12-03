import styles from "./TopBar.module.css";

interface TopBarProps {
  user: { name: string; role: "teacher" | "student" };
}

export function TopBar({ user }: TopBarProps) {
  const roleLabel = user.role === "teacher" ? "Docente" : "Estudiante";

  return <header className={styles.header}>
    <div className={styles.account}>
      <span aria-hidden="true" className={styles.avatar}>{user.name.charAt(0)}</span>
      <span className={styles.identity}><strong>{user.name}</strong><small>{roleLabel}</small></span>
    </div>
  </header>;
}
