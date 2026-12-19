import { useEffect, useRef, type ReactNode } from "react";
import { MicOff } from "@/components/workspace/Icons";
import styles from "./call.module.css";

interface Props {
  name: string;
  /** Loudness from 0 to 1, read every frame; it drives the ripple and the speaking border. */
  level: () => number;
  stream?: MediaStream | null;
  muted?: boolean;
  status?: string;
  /** Shown in a round avatar when there is no video. */
  avatar?: ReactNode;
  /** Replaces the avatar altogether. */
  figure?: ReactNode;
}

/** One participant, as in any video call: their picture or avatar, name and mic state. */
export function CallTile({ name, level, stream, muted, status, avatar, figure }: Props) {
  const tile = useRef<HTMLElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const latest = useRef(level);
  useEffect(() => {
    latest.current = level;
  });

  useEffect(() => {
    let smooth = 0;
    let frame = requestAnimationFrame(function tick() {
      smooth += (latest.current() - smooth) * 0.2;
      tile.current?.style.setProperty("--level", smooth.toFixed(3));
      tile.current?.toggleAttribute("data-speaking", smooth > 0.08);
      frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, []);

  useEffect(() => {
    if (video.current) video.current.srcObject = stream ?? null;
  }, [stream]);

  return (
    <section className={styles.tile} ref={tile} aria-label={name}>
      {stream ? (
        <video ref={video} autoPlay muted playsInline aria-label="Your camera" />
      ) : (
        figure ?? <span className={styles.avatar} aria-hidden="true">{avatar}</span>
      )}
      <span className={styles.name}>{name}</span>
      {status && <span className={styles.status} role="status">{status}</span>}
      {muted && <span className={styles.badge} role="img" aria-label="Muted"><MicOff /></span>}
    </section>
  );
}

export function initialsOf(name: string) {
  return name.split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase() || "You";
}
