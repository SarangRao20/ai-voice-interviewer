import { Suspense } from "react";
import { WorkspaceShell } from "@/components/recruiter/WorkspaceShell";
import { NewRoleForm } from "@/components/recruiter/NewRoleForm";
import { getForRecruiter } from "@/lib/server";
import styles from "@/components/recruiter/recruiter.module.css";

export const metadata = { title: "New interview role" };

export default function NewRolePage() {
  return <Suspense fallback={<p className={styles.checking}>Opening role setup…</p>}><RoleSetup /></Suspense>;
}

async function RoleSetup() {
  const me = await getForRecruiter<{ name: string }>("/api/auth/me");
  return <WorkspaceShell name={me.name} creating>
    <header className={styles.heading}><div><p>Interview setup</p><h1>New role</h1></div></header>
    <NewRoleForm />
  </WorkspaceShell>;
}
