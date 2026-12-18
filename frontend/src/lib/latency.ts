import type { LatencyStage } from "./types";

/** In the order they happen after the candidate stops speaking. */
export const LATENCY_STAGES: { key: LatencyStage; label: string }[] = [
  { key: "silenceMs", label: "Silence before the recogniser closes the segment" },
  { key: "sttMs", label: "Transcription" },
  { key: "waitMs", label: "Waiting to be sure the answer is finished" },
  { key: "thinkMs", label: "Choosing the next move" },
  { key: "speakMs", label: "Starting speech" },
];

export function formatSeconds(ms: number): string {
  return `${(ms / 1000).toFixed(1)} s`;
}
