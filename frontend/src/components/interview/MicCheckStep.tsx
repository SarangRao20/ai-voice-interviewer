import { Camera, CameraOff } from "@/components/workspace/Icons";
import type { useCamera } from "@/hooks/useCamera";
import type { useMicrophone } from "@/hooks/useMicrophone";
import { CallTile, initialsOf } from "./CallTile";
import call from "./call.module.css";
import styles from "./interview.module.css";

interface Props {
  microphone: ReturnType<typeof useMicrophone>;
  camera: ReturnType<typeof useCamera>;
  name: string;
  onJoin: () => void;
}

/** The waiting room before the call: see yourself, check the mic, then join. */
export function MicCheckStep({ microphone, camera, name, onJoin }: Props) {
  const { state, level, start } = microphone;

  return (
    <div className={styles.greenRoom}>
      <div className={`${call.room} ${call.preview}`}>
        <CallTile name={name || "You"} avatar={initialsOf(name)} stream={camera.stream} level={() => level} />
        <button data-off={!camera.stream} onClick={camera.toggle} aria-label={camera.stream ? "Turn camera off" : "Turn camera on"}>
          {camera.stream ? <Camera /> : <CameraOff />}
        </button>
      </div>
      <div className={styles.join}>
        <h1>Ready for your AI interview?</h1>
        <p>
          {state === "ready"
            ? "Say a sentence. The border lights up when we hear you."
            : state === "blocked"
              ? "The microphone is blocked. Allow it from the address bar, then try again."
              : "Your browser will ask for your microphone. Headphones give the clearest result."}
        </p>
        {state === "ready" ? (
          <button className={styles.primary} onClick={onJoin}>Join AI interview</button>
        ) : (
          <button className={styles.primary} disabled={state === "requesting"} onClick={start}>Allow microphone</button>
        )}
        <small>Your AI interviewer will transcribe your answers for the hiring team. {camera.blocked ? "The camera is blocked. Allow it from the address bar. " : ""}The camera is optional. Only you see it; it is not sent or recorded.</small>
      </div>
    </div>
  );
}
