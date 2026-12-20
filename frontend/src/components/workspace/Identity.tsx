import Link from "next/link";
import styles from "./identity.module.css";

export function Brand() {
  return (
    <Link className={styles.brand} href="/" aria-label="Roundzero home">
      <span className={styles.mark} aria-hidden="true"><i /><i /></span>
      Roundzero
    </Link>
  );
}
