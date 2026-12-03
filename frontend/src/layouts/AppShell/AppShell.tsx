import type { ReactNode } from "react";
import { BrandLogo } from "../../components/brand/BrandLogo/BrandLogo";
import { RoleNavigation } from "../../components/navigation/RoleNavigation/RoleNavigation";
import { TopBar } from "../../components/navigation/TopBar/TopBar";
import { Button } from "../../components/ui/Button/Button";
import { Icon } from "../../components/ui/Icon/Icon";
import { DemoRibbon } from "../../components/demo/DemoSurface";
import styles from "./AppShell.module.css";

interface AppShellProps {
  children: ReactNode;
  onSignOut: () => void;
  user: { name: string; role: "teacher" | "student" };
}

export function AppShell({ children, onSignOut, user }: AppShellProps) {
  return <div className={styles.app}>
    <DemoRibbon fullWidth />
    <div className={styles.shell}>
      <aside className={styles.sidebar}>
      <BrandLogo to="/" />
      <TopBar user={user} />
      <RoleNavigation role={user.role} />
      <div aria-hidden="true" className={styles.sidebarScene}><span className={styles.bookOne} /><span className={styles.bookTwo} /><span className={styles.plant} /></div>
      <Button className={styles.signOut} onClick={onSignOut} variant="secondary"><Icon name="signOut" />Salir</Button>
      </aside>
      <main className={styles.content}>{children}</main>
    </div>
  </div>;
}
