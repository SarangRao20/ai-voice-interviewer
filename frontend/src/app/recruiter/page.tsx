import { ArrowRight, Plus } from "@/components/workspace/Icons";
import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { WorkspaceShell } from "@/components/recruiter/WorkspaceShell";
import { RoleList } from "@/components/recruiter/RoleList";
import { getForRecruiter } from "@/lib/server";
import type { RoleSummary } from "@/lib/types";
import styles from "@/components/recruiter/recruiter.module.css";

export const metadata: Metadata = { title: "Interviews" };

interface CompletedInterview {
  id: string;
  candidate_name: string;
  title: string;
}

export default function RecruiterPage() {
  return <Suspense fallback={<p className={styles.checking}>Opening workspace…</p>}><RecruiterHome /></Suspense>;
}

async function RecruiterHome() {
  const [roles, interviews, me] = await Promise.all([
    getForRecruiter<RoleSummary[]>("/api/roles"),
    getForRecruiter<CompletedInterview[]>("/api/reviews"),
    getForRecruiter<{ name: string }>("/api/auth/me"),
  ]);

  return (
    <WorkspaceShell name={me.name}>
      <header className={styles.heading}>
        <h1>Interviews</h1>
        <Link className={styles.primary} href="/recruiter/new"><Plus /> New role</Link>
      </header>
      <section className={styles.section}>
        <h2>Open roles <small>{roles.length}</small></h2>
        <RoleList roles={roles} />
      </section>
      <section className={styles.section}>
        <h2>Completed interviews <small>{interviews.length}</small></h2>
        {interviews.length ? (
          <ul className={styles.reviews}>
            {interviews.map((item) => <li key={item.id}>
              <Link href={`/recruiter/${item.id}`}>
                <span className={styles.avatar} aria-hidden="true">{item.candidate_name.charAt(0).toUpperCase()}</span>
                <div><strong>{item.candidate_name}</strong><span>{item.title}</span></div>
                <b><ArrowRight /></b>
              </Link>
            </li>)}
          </ul>
        ) : <p className={styles.quiet}>Completed interviews will appear here with their transcript and assessment.</p>}
      </section>
    </WorkspaceShell>
  );
}
