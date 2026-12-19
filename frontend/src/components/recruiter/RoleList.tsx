import { ArrowRight, External } from "@/components/workspace/Icons";
import Link from "next/link";
import type { RoleSummary } from "@/lib/types";
import { CopyLink } from "./CopyLink";
import { InviteForm } from "./InviteForm";
import styles from "./recruiter.module.css";

export function RoleList({ roles }: { roles: RoleSummary[] }) {
  if (roles.length === 0) {
    return <div className={styles.empty}>
      <strong>Create your first interview role</strong>
      <span>Choose the questions and what a strong answer should cover.</span>
      <Link href="/recruiter/new">Set up a role <ArrowRight /></Link>
    </div>;
  }

  return (
    <ul className={styles.roles}>
      {roles.map((role) => (
        <li key={role.id}>
          <div className={styles.roleTitle}>
            <div><h3>{role.title}</h3>
            <p className={styles.meta}>
              {role.question_count} {role.question_count === 1 ? "question" : "questions"} · {role.duration_minutes} min ·{" "}
              {role.interview_count === 1 ? "1 candidate" : `${role.interview_count} candidates`}
            </p></div>
          </div>
          <div className={styles.actions}>
            <CopyLink path={`/interview/${role.token}`} className={styles.copy} />
            <Link href={`/interview/${role.token}`}>Candidate preview <External /></Link>
          </div>
          <InviteForm roleId={role.id} />
        </li>
      ))}
    </ul>
  );
}
