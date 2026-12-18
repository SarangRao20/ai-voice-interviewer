import styles from "./interview.module.css";

const BARS = 12;

export function LevelMeter({ level }: { level: number }) {
  return (
    <span className={styles.meter} role="meter" aria-label="Microphone level" aria-valuenow={Math.round(level * 100)}>
      {Array.from({ length: BARS }, (_, index) => (
        <span key={index} data-on={level * BARS > index} />
      ))}
    </span>
  );
}
