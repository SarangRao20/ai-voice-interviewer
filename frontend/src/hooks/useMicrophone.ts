import { useCallback, useEffect, useRef, useState } from "react";

type MicState = "idle" | "requesting" | "ready" | "blocked";

/** Owns the microphone stream and reports its loudness from 0 to 1. */
export function useMicrophone() {
  const [state, setState] = useState<MicState>("idle");
  const [level, setLevel] = useState(0);
  const release = useRef<(() => void) | null>(null);
  const input = useRef<{ context: AudioContext; source: MediaStreamAudioSourceNode } | null>(null);
  const mounted = useRef(true);

  const start = useCallback(async () => {
    setState("requesting");
    let stream: MediaStream | undefined;
    let context: AudioContext | undefined;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true },
      });
      if (!mounted.current) {
        stream?.getTracks().forEach((track) => track.stop());
        return;
      }
      context = new AudioContext({ sampleRate: 16000 });
      const source = context.createMediaStreamSource(stream);
      input.current = { context, source };
      const analyser = context.createAnalyser();
      source.connect(analyser);
      const samples = new Float32Array(analyser.fftSize);

      let frame = requestAnimationFrame(function measure() {
        analyser.getFloatTimeDomainData(samples);
        const power = samples.reduce((sum, value) => sum + value * value, 0) / samples.length;
        setLevel(Math.min(Math.sqrt(power) * 6, 1));
        frame = requestAnimationFrame(measure);
      });

      release.current = () => {
        cancelAnimationFrame(frame);
        stream?.getTracks().forEach((track) => track.stop());
        void context?.close();
        input.current = null;
      };
      setState("ready");
    } catch {
      stream?.getTracks().forEach((track) => track.stop());
      void context?.close();
      input.current = null;
      setState("blocked");
    }
  }, []);

  const stop = useCallback(() => {
    release.current?.();
    release.current = null;
    setState("idle");
  }, []);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      release.current?.();
    };
  }, []);

  return { state, level, input, start, stop };
}
