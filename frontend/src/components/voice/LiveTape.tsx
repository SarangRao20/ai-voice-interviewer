"use client";

import { useEffect, useRef } from "react";
import styles from "./tape.module.css";

interface Props {
  /** Loudness from 0 to 1 of the interviewer's voice, drawn above the line. */
  above?: () => number;
  /** Loudness from 0 to 1 of the candidate's microphone, drawn below the line. */
  below: number;
  thinking?: boolean;
  label: string;
}

const STEP = 7;
const SAMPLE_MS = 70;

/** The call as it is being recorded: history scrolls left from a playhead in the middle. */
export function LiveTape({ above, below, thinking = false, label }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const latest = useRef({ above, below, thinking });
  useEffect(() => {
    latest.current = { above, below, thinking };
  });

  useEffect(() => {
    const el = canvas.current;
    const context = el?.getContext("2d");
    if (!el || !context) return;
    const history: [number, number][] = [];
    let sampled = 0;
    let frame = requestAnimationFrame(function draw(time) {
      const { above, below, thinking } = latest.current;
      if (time - sampled >= SAMPLE_MS) {
        sampled = time;
        history.unshift([above?.() ?? 0, below]);
        history.length = Math.min(history.length, 400);
      }
      const ratio = window.devicePixelRatio || 1;
      const { clientWidth: width, clientHeight: height } = el;
      if (el.width !== Math.round(width * ratio) || el.height !== Math.round(height * ratio)) {
        el.width = Math.round(width * ratio);
        el.height = Math.round(height * ratio);
      }
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      context.clearRect(0, 0, width, height);
      // Colours come from the stylesheet, so both themes work.
      const { color: ink, outlineColor: accent, borderTopColor: rule } = getComputedStyle(el);
      const middle = height / 2;
      const head = Math.round(width / 2);
      const reach = middle - 6;

      context.fillStyle = rule;
      context.fillRect(0, middle - 0.5, head, 1);
      for (let x = head + STEP; x < width; x += STEP) context.fillRect(x, middle - 1, 2, 2);

      history.forEach(([voice, mic], index) => {
        const x = head - (index + 1) * STEP;
        if (x < -STEP) return;
        if (voice > 0.02) {
          const size = Math.max(3, voice * reach);
          context.fillStyle = accent;
          context.fillRect(x, middle - 1 - size, 3, size);
        }
        if (mic > 0.04) {
          context.fillStyle = ink;
          context.fillRect(x, middle + 1, 3, Math.max(3, mic * reach));
        }
      });

      context.fillStyle = accent;
      context.globalAlpha = thinking ? 0.35 + 0.65 * Math.abs(Math.sin(time / 320)) : 1;
      context.fillRect(head, 4, 2, height - 8);
      context.globalAlpha = 1;
      frame = requestAnimationFrame(draw);
    });
    return () => cancelAnimationFrame(frame);
  }, []);

  return <canvas ref={canvas} className={styles.tape} role="img" aria-label={label} />;
}
