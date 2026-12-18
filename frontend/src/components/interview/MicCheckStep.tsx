import type { useMicrophone } from "@/hooks/useMicrophone";
import { LevelMeter } from "./LevelMeter";
import styles from "./interview.module.css";

interface Props {
  microphone: ReturnType<typeof useMicrophone>;
  onJoin: () => void;
}

export function MicCheckStep({ microphone, onJoin }: Props) {
  const { state, level, start } = microphone;

  return (
    <>
      <h1>Check your microphone</h1>
      {state === "ready" ? (
        <>
          <p>Say a sentence. The bars should move while you speak.</p>
          <LevelMeter level={level} />
          <button className={styles.primary} onClick={onJoin}>
            Start interview
          </button>
        </>
      ) : (
        <>
          <p>
            {state === "blocked"
              ? "The microphone is blocked. Allow it from the address bar, then try again."
              : "Your browser will ask for permission. Headphones give the clearest result."}
          </p>
          <button className={styles.primary} disabled={state === "requesting"} onClick={start}>
            Allow microphone
          </button>
        </>
      )}
    </>
  );
}
