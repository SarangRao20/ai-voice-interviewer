import Link from "next/link";
import styles from "./identity.module.css";

export function Brand() {
  return (
    <Link className={styles.brand} href="/" aria-label="AI Voice Interviewer home">
      <span className={styles.mark} aria-hidden="true"><i /><i /><i /><i /><i /><i /><i /><i /></span>
      AI Voice Interviewer
    </Link>
  );
}
