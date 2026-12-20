"use client";

import { useEffect, useState, type ReactNode } from "react";
import s from "./architecture.module.css";

const NAV_ITEMS = [
  { id: "sec-map", label: "System map" },
  { id: "sec-turn", label: "Live turn" },
  { id: "sec-fsm", label: "State machine" },
  { id: "sec-adk", label: "ADK tree" },
  { id: "sec-router", label: "Router" },
  { id: "sec-eval", label: "Evaluation" },
  { id: "sec-resilience", label: "Disruptions" },
  { id: "sec-fairness", label: "Fairness" },
  { id: "sec-scale", label: "Scale" },
  { id: "sec-stack", label: "Stack" },
] as const;

export function SectionNav() {
  const [active, setActive] = useState<string>("sec-map");

  useEffect(() => {
    const sections = NAV_ITEMS.map((item) => document.getElementById(item.id)).filter(
      (el): el is HTMLElement => el !== null,
    );
    if (!sections.length) return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]) setActive(visible[0].target.id);
      },
      { rootMargin: "-15% 0px -65% 0px", threshold: 0.01 },
    );
    for (const el of sections) observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <nav className={s.jumpNav} aria-label="Architecture sections">
      {NAV_ITEMS.map((item) => (
        <a
          key={item.id}
          href={`#${item.id}`}
          className={active === item.id ? `${s.jumpLink} ${s.jumpLinkActive}` : s.jumpLink}
        >
          {item.label}
        </a>
      ))}
    </nav>
  );
}

type FlowFilter = "all" | "web" | "live" | "report";

const FLOW_OPTIONS: Array<{ value: FlowFilter; label: string; color?: string }> = [
  { value: "all", label: "All flows" },
  { value: "web", label: "Web", color: "var(--muted)" },
  { value: "live", label: "Live call", color: "var(--accent)" },
  { value: "report", label: "Report pipeline", color: "var(--partial-ink)" },
];

export function InteractiveSystemMap({ children }: { children: ReactNode }) {
  const [flow, setFlow] = useState<FlowFilter>("all");

  return (
    <figure className={s.figure} data-flow={flow}>
      <div className={s.figBar}>
        <span className={s.figTitle}>Services and external providers</span>
        <div className={s.filterGroup} role="group" aria-label="Highlight system flow">
          {FLOW_OPTIONS.map((option) => (
            <button
              key={option.value}
              type="button"
              className={flow === option.value ? `${s.filterBtn} ${s.filterBtnActive}` : s.filterBtn}
              aria-pressed={flow === option.value}
              onClick={() => setFlow(option.value)}
            >
              {option.color && <span className={s.swatch} style={{ background: option.color }} />}
              {option.label}
            </button>
          ))}
        </div>
      </div>
      <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable system architecture diagram">
        {children}
      </div>
      <figcaption className={s.caption}>
        Click a flow filter above to isolate web requests, the live WebSocket audio loop, or the asynchronous Redis/Celery report pipeline.
      </figcaption>
    </figure>
  );
}
