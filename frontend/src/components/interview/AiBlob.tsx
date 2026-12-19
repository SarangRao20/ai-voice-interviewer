import { useEffect, useRef } from "react";
import type { InterviewStatus } from "@/lib/types";
import styles from "./call.module.css";

/** The interviewer: a soft shape that moves with its own voice, watches while the
 * candidate talks and looks away while it thinks. */
export function AiBlob({ status, voiceLevel }: { status: InterviewStatus; voiceLevel: () => number }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const latest = useRef({ status, voiceLevel });
  useEffect(() => {
    latest.current = { status, voiceLevel };
  });

  useEffect(() => {
    const el = canvas.current;
    const context = el?.getContext("2d");
    if (!el || !context) return;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let voice = 0;
    let phase = 0;
    let lookUp = 0;
    let before = performance.now();
    let frame = requestAnimationFrame(function draw(time) {
      const { status, voiceLevel } = latest.current;
      const passed = Math.min(time - before, 50) / 1000;
      before = time;
      voice += ((status === "speaking" ? voiceLevel() : 0) - voice) * 0.2;
      if (!still) phase += passed * (status === "thinking" || status === "connecting" ? 2.6 : 0.9 + voice * 4);
      lookUp += ((status === "thinking" ? 1 : 0) - lookUp) * 0.1;

      const size = el.clientWidth;
      const ratio = window.devicePixelRatio || 1;
      if (el.width !== Math.round(size * ratio)) el.width = el.height = Math.round(size * ratio);
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      context.clearRect(0, 0, size, size);
      // Colours come from the stylesheet, so both schemes work.
      const { color: body, outlineColor: face } = getComputedStyle(el);
      const middle = size / 2;

      // Three layers of the same wobbling outline: two faint echoes and the body.
      for (const [scale, alpha, offset] of [[1.3, 0.16, 2.1], [1.16, 0.3, 4.2], [1, 1, 0]]) {
        const radius = size * 0.3 * scale * (1 + voice * 0.12 * scale);
        const wobble = 0.025 + voice * 0.11;
        context.beginPath();
        for (let step = 0; step <= 90; step++) {
          const angle = (step / 90) * Math.PI * 2;
          const bend = Math.sin(angle * 3 + phase + offset) * 0.6 + Math.sin(angle * 5 - phase * 1.4 + offset) * 0.4;
          const reach = radius * (1 + bend * wobble);
          context.lineTo(middle + Math.cos(angle) * reach, middle + Math.sin(angle) * reach);
        }
        context.globalAlpha = alpha;
        context.fillStyle = body;
        context.fill();
      }

      // Eyes: they blink every few seconds, and drift up while it is thinking.
      const blink = !still && time % 4200 < 130 ? 0.12 : 1;
      const width = size * 0.042;
      const height = size * (0.085 + voice * 0.025) * blink;
      context.globalAlpha = 1;
      context.fillStyle = face;
      for (const side of [-1, 1]) {
        const x = middle + side * size * 0.075 + lookUp * size * 0.035;
        const y = middle - lookUp * size * 0.05;
        context.beginPath();
        context.roundRect(x - width / 2, y - height / 2, width, height, width / 2);
        context.fill();
      }
      frame = requestAnimationFrame(draw);
    });
    return () => cancelAnimationFrame(frame);
  }, []);

  return <canvas ref={canvas} className={styles.blob} aria-hidden="true" />;
}
