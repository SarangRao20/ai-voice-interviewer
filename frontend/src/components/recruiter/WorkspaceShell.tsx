import Link from "next/link";
import type { ReactNode } from "react";
import { Plus, Rows } from "@/components/workspace/Icons";
import { Brand } from "@/components/workspace/Identity";
import { SignOutButton } from "@/components/auth/SignOutButton";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import styles from "./recruiter.module.css";

export function WorkspaceShell({ name, creating = false, children }: { name: string; creating?: boolean; children: ReactNode }) {
  return (
    <div className={styles.shell}>
      <aside className={styles.sidebar}>
        <Brand />
        <nav aria-label="Recruiter workspace">
          <Link href="/recruiter" aria-current={!creating ? "page" : undefined}><Rows /> Interviews</Link>
          <Link href="/recruiter/new" aria-current={creating ? "page" : undefined}><Plus /> New role</Link>
        </nav>
        <div className={styles.account}>
          <ThemeToggle />
          <div><strong>{name}</strong><SignOutButton className={styles.signOut} /></div>
        </div>
      </aside>
      <main className={styles.page}>{children}</main>
    </div>
  );
}
