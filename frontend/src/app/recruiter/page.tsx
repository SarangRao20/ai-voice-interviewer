import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { SignOutButton } from "@/components/auth/SignOutButton";
import { NewRoleForm } from "@/components/recruiter/NewRoleForm";
import { RoleList } from "@/components/recruiter/RoleList";
import { getForRecruiter } from "@/lib/server";
import type { RoleSummary } from "@/lib/types";
import styles from "@/components/recruiter/recruiter.module.css";

export const metadata: Metadata = { title: "Interviews" };

export default function RecruiterPage() {
  return (
    <main className={styles.page}>
      <nav>
        <h1>Interviews</h1>
        <SignOutButton />
      </nav>
      <Suspense fallback={<p>Loading interviews…</p>}>
        <Roles />
      </Suspense>
      <Suspense fallback={null}><Completed /></Suspense>
      <NewRoleForm />
    </main>
  );
}

async function Roles() {
  const roles = await getForRecruiter<RoleSummary[]>("/api/roles");
  return <RoleList roles={roles} />;
}

async function Completed() {
  const interviews = await getForRecruiter<{ id: string; candidate_name: string; title: string }[]>("/api/reviews");
  if (!interviews.length) return null;
  return (
    <section>
      <h2>Completed interviews</h2>
      <ul className={styles.roles}>
        {interviews.map((item) => <li key={item.id}>
          <Link href={`/recruiter/${item.id}`}>{item.candidate_name} · {item.title}</Link>
        </li>)}
      </ul>
    </section>
  );
}
