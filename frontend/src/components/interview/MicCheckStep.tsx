import { LiveTape } from "@/components/voice/LiveTape";
import type { useMicrophone } from "@/hooks/useMicrophone";
import styles from "./interview.module.css";

interface Props {
  microphone: ReturnType<typeof useMicrophone>;
  onJoin: () => void;
}

export function MicCheckStep({ microphone, onJoin }: Props) {
  const { state, level, start } = microphone;

  return (
    <div className={styles.narrow}>
      <h1>Check your microphone</h1>
      {state === "ready" ? (
        <>
          <p>Say a sentence. It should draw below the line as you speak.</p>
          <div className={styles.check}><LiveTape below={level} label="Your microphone level" /></div>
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
    </div>
  );
}
