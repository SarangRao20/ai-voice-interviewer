import { useEffect, useState } from "react";

export function useCountdown(seconds: number): number {
  const [remaining, setRemaining] = useState(seconds);

  useEffect(() => {
    const startedAt = Date.now();
    const timer = setInterval(() => {
      const elapsed = Math.floor((Date.now() - startedAt) / 1000);
      setRemaining(Math.max(seconds - elapsed, 0));
    }, 250);
    return () => clearInterval(timer);
  }, [seconds]);

  return remaining;
}
