import { useCallback, useEffect, useRef, useState } from "react";

/** An optional self-view, like any video call. The picture never leaves the browser. */
export function useCamera() {
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [blocked, setBlocked] = useState(false);
  const current = useRef<MediaStream | null>(null);
  // Bumped on every change, so a permission answered late cannot turn the camera back on.
  const request = useRef(0);

  const stop = useCallback(() => {
    request.current += 1;
    current.current?.getTracks().forEach((track) => track.stop());
    current.current = null;
    setStream(null);
  }, []);

  const toggle = useCallback(async () => {
    if (current.current) return stop();
    const mine = ++request.current;
    try {
      const next = await navigator.mediaDevices.getUserMedia({ video: { width: 1280, height: 720 } });
      if (mine !== request.current) return next.getTracks().forEach((track) => track.stop());
      current.current = next;
      setStream(next);
      setBlocked(false);
    } catch {
      setBlocked(true);
    }
  }, [stop]);

  useEffect(() => stop, [stop]);

  return { stream, blocked, toggle, stop };
}
