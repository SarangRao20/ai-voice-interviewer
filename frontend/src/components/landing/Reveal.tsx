"use client";

import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useEffect, useRef, type ReactNode } from "react";

/** Plays the entrance of its `data-reveal` children, and draws its `data-draw` rule, when scrolled to. */
export function Reveal({ children, className }: { children: ReactNode; className?: string }) {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const media = gsap.matchMedia(root);
    media.add("(prefers-reduced-motion: no-preference)", () => {
      const timeline = gsap.timeline({ scrollTrigger: { trigger: root.current, start: "top 75%" } });
      if (root.current?.querySelector("[data-draw]")) {
        timeline.from("[data-draw]", { scaleX: 0, transformOrigin: "left", duration: 1.1, ease: "power2.inOut" });
      }
      timeline.from("[data-reveal]", { autoAlpha: 0, y: 36, duration: 0.7, ease: "power3.out", stagger: 0.14 }, 0.15);
    });
    return () => media.revert();
  }, []);

  return <div className={className} ref={root}>{children}</div>;
}
