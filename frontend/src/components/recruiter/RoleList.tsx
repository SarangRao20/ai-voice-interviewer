import Link from "next/link";
import type { RoleSummary } from "@/lib/types";
import { CopyLink } from "./CopyLink";
import styles from "./recruiter.module.css";

export function RoleList({ roles }: { roles: RoleSummary[] }) {
  if (roles.length === 0) {
    return <p className={styles.empty}>No interviews yet. Create one below and send the link to candidates.</p>;
  }

  return (
    <ul className={styles.roles}>
      {roles.map((role) => (
        <li key={role.id}>
          <div>
            <h3>{role.title}</h3>
            <p>
              {role.question_count} questions, {role.duration_minutes} minutes.{" "}
              {role.interview_count === 1 ? "1 candidate" : `${role.interview_count} candidates`} so far.
            </p>
          </div>
          <Link href={`/interview/${role.token}`}>Preview</Link>
          <CopyLink path={`/interview/${role.token}`} />
        </li>
      ))}
    </ul>
  );
}
