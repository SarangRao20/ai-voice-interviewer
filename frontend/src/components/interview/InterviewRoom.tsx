import { useEffect, useState } from "react";
import { Camera, CameraOff, Captions, HangUp, Mic, MicOff } from "@/components/workspace/Icons";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import type { useCamera } from "@/hooks/useCamera";
import { useCountdown } from "@/hooks/useCountdown";
import type { Caption } from "@/lib/interviewCall";
import { formatClock } from "@/lib/time";
import type { InterviewStatus, PublicRole } from "@/lib/types";
import { AiBlob } from "./AiBlob";
import { CallTile, initialsOf } from "./CallTile";
import styles from "./call.module.css";

const STATE_LABELS: Record<InterviewStatus, string> = {
  connecting: "Connecting…",
  speaking: "Speaking",
  thinking: "Thinking…",
  listening: "Listening",
  ending: "Saving your interview…",
};

interface Props {
  role: PublicRole;
  candidate: string;
  camera: ReturnType<typeof useCamera>;
  micLevel: number;
  voiceLevel: () => number;
  seconds: number;
  status: InterviewStatus;
  question: string;
  progress: string;
  caption: Caption | null;
  muted: boolean;
  onMute: (muted: boolean) => void;
  onEnd: () => void;
  onSignal: (message: "done" | "hold:on" | "hold:off") => void;
}

export function InterviewRoom(props: Props) {
  const { role, candidate, camera, status, question, progress, caption, muted } = props;
  const remaining = useCountdown(props.seconds);
  const [captions, setCaptions] = useState(true);
  const [hold, setHold] = useState(false);
  const { onSignal } = props;

  // Enter is "Done". On a focused button it keeps its usual meaning.
  useEffect(() => {
    if (status !== "listening") return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Enter" && !event.repeat && !(event.target instanceof HTMLButtonElement)) onSignal("done");
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onSignal, status]);
  const total = Number(progress.split(" of ")[1] ?? 0);
  const current = Number(progress.match(/\d+/)?.[0] ?? 0);

  return (
    <div className={styles.room}>
      <main className={styles.stage}>
        <header className={styles.ask}>
          <p>{progress || "Getting ready"}</p>
          <span className={styles.progress} aria-hidden="true">
            {Array.from({ length: total }, (_, index) => (
              <i key={index} data-done={index < current} />
            ))}
          </span>
          {/* Keyed so each new question fades in. */}
          <h1 key={question}>{question || "Joining the room…"}</h1>
        </header>

        <div className={styles.tiles}>
          <CallTile
            name="AI interviewer"
            status={STATE_LABELS[status]}
            figure={<AiBlob status={status} voiceLevel={props.voiceLevel} />}
            level={() => (status === "speaking" ? props.voiceLevel() : 0)}
          />
          <CallTile
            name={candidate ? `${candidate} (you)` : "You"}
            avatar={initialsOf(candidate)}
            stream={camera.stream}
            muted={muted}
            level={() => (muted ? 0 : props.micLevel)}
          />
        </div>

        {/* Always takes its space, so the tiles never jump or get covered. */}
        <p className={styles.caption} aria-live="polite">
          {captions && caption?.text ? (
            <span>
              <strong>{caption.speaker === "candidate" ? "You" : "Interviewer"}</strong> {caption.text}
            </span>
          ) : null}
        </p>
      </main>

      <footer className={styles.bar}>
        <p className={styles.meeting}>
          <time aria-label="Time left">{formatClock(remaining)}</time>
          <span>{role.title} interview</span>
        </p>
        <div className={styles.controls}>
          <button data-off={muted} onClick={() => props.onMute(!muted)} aria-label={muted ? "Unmute" : "Mute"} title={muted ? "Unmute" : "Mute"}>
            {muted ? <MicOff /> : <Mic />}
          </button>
          <button data-off={!camera.stream} onClick={camera.toggle} aria-label={camera.stream ? "Turn camera off" : "Turn camera on"} title={camera.blocked ? "Camera is blocked. Allow it from the address bar." : "Only you see your camera"}>
            {camera.stream ? <Camera /> : <CameraOff />}
          </button>
          <button aria-pressed={captions} onClick={() => setCaptions(!captions)} aria-label="Captions" title="Captions">
            <Captions />
          </button>
          <button className={styles.pill} aria-pressed={hold} title="The interviewer waits until you press Done" onClick={() => {
            onSignal(hold ? "hold:off" : "hold:on");
            setHold(!hold);
          }}>
            Let me finish
          </button>
          <button className={styles.pill} disabled={status !== "listening"} title="I have finished answering (Enter)" onClick={() => onSignal("done")}>
            Done
          </button>
          <button className={styles.leave} disabled={status === "ending"} onClick={props.onEnd} aria-label="End interview" title="End interview">
            <HangUp />
          </button>
        </div>
        <ThemeToggle />
      </footer>
    </div>
  );
}
