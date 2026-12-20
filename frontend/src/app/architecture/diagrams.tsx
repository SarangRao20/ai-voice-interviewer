"use client";

import type { KeyboardEvent } from "react";
import type { FlowFilter, SystemNodeId } from "./data";
import s from "./architecture.module.css";

interface SystemMapDiagramProps {
  flow: FlowFilter;
  selectedNode: SystemNodeId;
  onSelectNode: (id: SystemNodeId) => void;
}

const NODE_FLOWS: Record<SystemNodeId, FlowFilter[]> = {
  candidate: ["live"],
  recruiter: ["web"],
  caddy: ["web", "live"],
  nextjs: ["web"],
  fastapi: ["web", "live", "adapter", "report"],
  postgres: ["web", "live", "report"],
  redis: ["web", "report"],
  celery: ["report"],
  gnani_stt: ["live"],
  gnani_tts: ["live"],
  llm_pool: ["live", "adapter", "report"],
};

function handleNodeKey(e: KeyboardEvent<SVGGElement>, onSelect: () => void) {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    onSelect();
  }
}

export function SystemMapDiagram({ flow, selectedNode, onSelectNode }: SystemMapDiagramProps) {
  const nodeClass = (id: SystemNodeId, variant: "base" | "accent" | "report" = "base") => {
    const active = flow === "all" || NODE_FLOWS[id].includes(flow);
    const selected = selectedNode === id;
    const classes = [s.svgNode];
    if (variant === "accent") classes.push(s.svgNodeAccent);
    if (variant === "report") classes.push(s.svgNodeReport);
    if (selected) classes.push(s.svgNodeSelected);
    if (!active) classes.push(s.svgDimmed);
    return classes.join(" ");
  };

  const wireClass = (group: Exclude<FlowFilter, "all">) => {
    const base =
      group === "live"
        ? s.wireLive
        : group === "report"
          ? s.wireReport
          : group === "adapter"
            ? s.wireAdapter
            : s.wireWeb;
    if (flow === "all") return base;
    if (flow === group) return `${base} ${s.wireActive}`;
    return `${base} ${s.svgDimmed}`;
  };

  const labelClass = (group: Exclude<FlowFilter, "all">) =>
    flow === "all" || flow === group ? s.wireLabel : `${s.wireLabel} ${s.svgDimmed}`;

  const renderNode = (
    id: SystemNodeId,
    x: number,
    y: number,
    w: number,
    h: number,
    title: string,
    sub: string,
    variant: "base" | "accent" | "report" = "base",
    sub2?: string,
  ) => {
    const select = () => onSelectNode(id);
    return (
      <g
        role="button"
        tabIndex={0}
        aria-label={`Inspect ${title}`}
        aria-pressed={selectedNode === id}
        className={nodeClass(id, variant)}
        onClick={select}
        onKeyDown={(e) => handleNodeKey(e, select)}
      >
        <rect x={x} y={y} width={w} height={h} rx="8" className={s.nodeBox} />
        <text x={x + w / 2} y={y + (sub2 ? 25 : h / 2 - 4)} textAnchor="middle" fontSize="13" fontWeight="600" className={s.svgInk}>
          {title}
        </text>
        <text x={x + w / 2} y={y + (sub2 ? 43 : h / 2 + 13)} textAnchor="middle" fontSize="10.8" className={s.svgMuted}>
          {sub}
        </text>
        {sub2 && (
          <text x={x + w / 2} y={y + 58} textAnchor="middle" fontSize="10.2" className={variant === "accent" ? s.svgAccent : s.svgMuted}>
            {sub2}
          </text>
        )}
      </g>
    );
  };

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 900 }}
      viewBox="0 0 1040 430"
      role="img"
      aria-labelledby="sysmap-title sysmap-desc"
    >
      <title id="sysmap-title">System architecture map</title>
      <desc id="sysmap-desc">
        Interactive architecture map showing Candidate and Recruiter browsers connecting via Caddy to Next.js and
        FastAPI+ADK, backed by PostgreSQL, Redis, and a Celery worker, calling Gnani STT, Gnani TTS, and Groq/Gemini
        models with circular API key rotation. Click any node to inspect its files, limits, and failure behavior.
      </desc>
      <defs>
        <marker id="m-web" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkWeb} />
        </marker>
        <marker id="m-live" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkLive} />
        </marker>
        <marker id="m-report" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkReport} />
        </marker>
        <marker id="m-adapter" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkAdapter} />
        </marker>
      </defs>

      {/* Column headers & VM boundary */}
      <text x="24" y="28" fontSize="10.5" fontWeight="600" letterSpacing="0.08em" className={s.svgMuted}>
        CLIENTS
      </text>
      <rect x="218" y="14" width="528" height="400" rx="12" className={s.vmFrame} />
      <text x="236" y="34" fontSize="10.5" fontWeight="600" letterSpacing="0.08em" className={s.svgMuted}>
        SINGLE VM · DOCKER COMPOSE
      </text>
      <text x="794" y="28" fontSize="10.5" fontWeight="600" letterSpacing="0.08em" className={s.svgMuted}>
        EXTERNAL PROVIDERS
      </text>

      {/* Orthogonal Connectors (drawn behind nodes) */}
      {/* WEB */}
      <path d="M 176 236 L 200 236 L 200 184 L 242 184" className={wireClass("web")} markerEnd="url(#m-web)" />
      <text x="197" y="253" textAnchor="end" fontSize="10" className={labelClass("web")}>HTTPS</text>

      <path d="M 346 154 L 382 154 L 382 96 L 414 96" className={wireClass("web")} markerEnd="url(#m-web)" />
      <text x="382" y="88" textAnchor="middle" fontSize="9.8" className={labelClass("web")}>pages</text>

      <path d="M 346 176 L 414 176" className={wireClass("web")} markerEnd="url(#m-web)" />
      <text x="380" y="168" textAnchor="middle" fontSize="9.8" className={labelClass("web")}>/api</text>

      {/* LIVE */}
      <path d="M 176 112 L 200 112 L 200 156 L 242 156" className={wireClass("live")} markerStart="url(#m-live)" markerEnd="url(#m-live)" />
      <text x="200" y="102" textAnchor="middle" fontSize="9.8" fontWeight="600" className={labelClass("live")}>WS /ws</text>

      <path d="M 346 196 L 382 196 L 382 214 L 414 214" className={wireClass("live")} markerStart="url(#m-live)" markerEnd="url(#m-live)" />

      {/* FastAPI -> Gnani STT */}
      <path d="M 594 178 L 710 178 L 710 92 L 792 92" className={wireClass("live")} markerStart="url(#m-live)" markerEnd="url(#m-live)" />
      <text x="710" y="83" textAnchor="middle" fontSize="9.8" className={labelClass("live")}>32 ms PCM</text>

      {/* FastAPI -> Gnani TTS */}
      <path d="M 594 198 L 792 198" className={wireClass("live")} markerStart="url(#m-live)" markerEnd="url(#m-live)" />
      <text x="692" y="191" textAnchor="middle" fontSize="9.8" className={labelClass("live")}>audio chunks</text>

      {/* FastAPI -> LLM Pool (live call) */}
      <path d="M 594 218 L 710 218 L 710 300 L 792 300" className={wireClass("live")} markerEnd="url(#m-live)" />
      <text x="710" y="292" textAnchor="middle" fontSize="9.8" className={labelClass("live")}>1 call ≤ 4 s</text>

      {/* FastAPI -> Postgres (checkpoints) */}
      <path d="M 468 238 L 468 282 L 320 282 L 320 318" className={wireClass("live")} markerStart="url(#m-live)" markerEnd="url(#m-live)" />
      <text x="394" y="274" textAnchor="middle" fontSize="9.8" className={labelClass("live")}>JSONB checkpoints</text>

      {/* ADAPTER (off live path: Q2+ async) */}
      <path d="M 594 232 L 690 232 L 690 322 L 792 322" className={wireClass("adapter")} markerEnd="url(#m-adapter)" />
      <text x="690" y="336" textAnchor="middle" fontSize="9.5" className={labelClass("adapter")}>Q2+ adapter</text>

      {/* REPORT */}
      <path d="M 504 238 L 504 318" className={wireClass("report")} markerEnd="url(#m-report)" />
      <text x="512" y="286" fontSize="9.6" className={labelClass("report")}>enqueue</text>

      <path d="M 568 354 L 598 354" className={wireClass("report")} markerEnd="url(#m-report)" />

      {/* Celery -> LLM Pool */}
      <path d="M 724 354 L 792 354" className={wireClass("report")} markerEnd="url(#m-report)" />

      {/* Celery -> Postgres */}
      <path d="M 661 388 L 661 402 L 320 402 L 320 388" className={wireClass("report")} markerEnd="url(#m-report)" />
      <text x="490" y="397" textAnchor="middle" fontSize="9.5" className={labelClass("report")}>verified findings → Postgres</text>

      {/* Nodes */}
      {renderNode("candidate", 24, 76, 152, 70, "Candidate", "16 kHz PCM + audio", "accent")}
      {renderNode("recruiter", 24, 200, 152, 70, "Recruiter", "Roles, links & review", "base")}

      {renderNode("caddy", 242, 138, 104, 76, "Caddy", "Auto HTTPS", "base", "& WS proxy")}
      {renderNode("nextjs", 414, 62, 180, 68, "Next.js 16", "React 19 · TS · CSS", "base")}
      {renderNode("fastapi", 414, 156, 180, 82, "FastAPI + ADK", "Python 3.13 · asyncpg", "accent", "InterviewerAgent + Trace")}

      {renderNode("postgres", 242, 318, 156, 70, "PostgreSQL", "Checkpoints & evidence", "base")}
      {renderNode("redis", 436, 318, 132, 70, "Redis", "Sessions & queue", "base")}
      {renderNode("celery", 598, 318, 126, 70, "Celery worker", "Reports (≤ 3 tries)", "report")}

      {renderNode("gnani_stt", 792, 58, 224, 68, "Gnani STT", "prisma-v3.0 · indic-auto", "accent")}
      {renderNode("gnani_tts", 792, 164, 224, 68, "Gnani TTS", "timbre-v3.0 · Sunaina", "accent")}
      {renderNode("llm_pool", 792, 276, 224, 96, "Groq & Gemini", "Live: Qwen → gpt-oss → Gem", "base", "Round-robin key ring")}
    </svg>
  );
}

export function OneTurnSequenceDiagram() {
  const lanes = [
    { x: 86, label: "Browser" },
    { x: 262, label: "Session" },
    { x: 438, label: "Gnani STT" },
    { x: 614, label: "Router & ADK" },
    { x: 790, label: "Engine & DB" },
    { x: 966, label: "Gnani TTS" },
  ];

  const steps: Array<{
    y: number;
    from: number;
    to: number;
    label: string;
    tone: "live" | "muted" | "base";
    self?: boolean;
  }> = [
    { y: 92, from: 0, to: 1, label: "1. 16 kHz PCM in 32 ms frames", tone: "live" },
    { y: 128, from: 1, to: 2, label: "2. Stream 1024 B frames · 250 ms silence close", tone: "live" },
    { y: 164, from: 2, to: 1, label: "3. Segment arrives → speculative draft starts", tone: "muted" },
    { y: 204, from: 1, to: 3, label: "4. pre_route() checks clear intents (0 ms)", tone: "base" },
    { y: 242, from: 1, to: 3, label: "5. Run 1 phase LlmAgent (≤ 4 s across backups)", tone: "live" },
    { y: 280, from: 3, to: 4, label: "6. after_model_callback: parse + quote check", tone: "base" },
    { y: 318, from: 4, to: 4, label: "7. engine.next_move(): clock & caps", tone: "base", self: true },
    { y: 356, from: 4, to: 1, label: "8. Cleanup drops fragments & repeats", tone: "base" },
    { y: 394, from: 1, to: 4, label: "9. Checkpoint turn + TurnTrace to Postgres", tone: "live" },
    { y: 432, from: 1, to: 5, label: "10. Stream reply PCM (barge-in cancels at 0.6 s)", tone: "live" },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 900 }}
      viewBox="0 0 1052 468"
      role="img"
      aria-labelledby="turn-title turn-desc"
    >
      <title id="turn-title">One spoken turn from microphone to reply audio</title>
      <desc id="turn-desc">
        Ten steps from 32 ms microphone frames through Gnani STT, adaptive wait overlapped with speculative draft,
        zero-millisecond pre_route check, single phase LlmAgent call, quote verification, engine.next_move,
        checkpoint persistence, and streamed Gnani TTS reply with barge-in cancellation at 0.6 seconds.
      </desc>
      <defs>
        <marker id="t-base" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkWeb} />
        </marker>
        <marker id="t-live" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkLive} />
        </marker>
      </defs>

      {/* Overlapped wait-band behind steps 3–4 */}
      <rect x="200" y="150" width="124" height="68" rx="6" className={s.overlapBand} />
      <text x="262" y="189" textAnchor="middle" fontSize="9.2" fontWeight="600" className={s.svgReport}>
        wait 0.8–3.5 s
      </text>

      {lanes.map((lane) => (
        <g key={lane.label}>
          <rect x={lane.x - 68} y="16" width="136" height="34" rx="6" className={s.laneHead} />
          <text x={lane.x} y="37" textAnchor="middle" fontSize="11.8" fontWeight="600" className={s.svgInk}>
            {lane.label}
          </text>
          <line x1={lane.x} y1="50" x2={lane.x} y2="448" className={s.laneGuide} />
        </g>
      ))}

      {steps.map((step) => {
        const x1 = lanes[step.from].x;
        const x2 = lanes[step.to].x;
        const isLive = step.tone === "live";
        const strokeClass = isLive ? s.seqLive : step.tone === "muted" ? s.seqMuted : s.seqBase;
        const marker = isLive ? "url(#t-live)" : "url(#t-base)";
        const labelX = step.self ? x1 + 48 : (x1 + x2) / 2;
        const anchor = step.self ? "start" : "middle";

        return (
          <g key={step.label}>
            {step.self ? (
              <path
                d={`M ${x1} ${step.y - 8} H ${x1 + 36} V ${step.y + 8} H ${x1 + 4}`}
                className={s.seqBase}
                markerEnd={marker}
              />
            ) : (
              <line x1={x1} y1={step.y} x2={x2} y2={step.y} className={strokeClass} markerEnd={marker} />
            )}
            <text
              x={labelX}
              y={step.self ? step.y + 4 : step.y - 7}
              textAnchor={anchor}
              fontSize="10.8"
              className={s.seqText}
            >
              {step.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function StateMachineDiagram() {
  const phases = [
    { x: 20, w: 112, title: "Mic check", sub: "audio ready?" },
    { x: 162, w: 122, title: "Introduction", sub: "never scored" },
    { x: 314, w: 158, title: "Role questions", sub: "common rubric", accent: true },
    { x: 502, w: 132, title: "Resume (opt.)", sub: "0–2 questions" },
    { x: 664, w: 136, title: "Explore", sub: "unscored · ≥ 90 s" },
    { x: 830, w: 102, title: "Wrap-up", sub: "≥ 60 s left" },
    { x: 962, w: 80, title: "Closing", sub: "end call", end: true },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 900 }}
      viewBox="0 0 1062 246"
      role="img"
      aria-labelledby="fsm-title fsm-desc"
    >
      <title id="fsm-title">Interview phase state machine</title>
      <desc id="fsm-desc">
        Phases move left to right: Mic check, Introduction, Role questions with an inner loop for probe, explain,
        reframe, repeat and wait, optional Resume questions, unscored Explore strengths, Wrap-up, and Closing.
        Restart loops back from Introduction to Mic check once. Skip intro bypasses Introduction if remaining time
        is too short. Stop or time expiry routes directly to Closing.
      </desc>
      <defs>
        <marker id="fsm-l" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkLive} />
        </marker>
        <marker id="fsm-m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkWeb} />
        </marker>
        <marker id="fsm-w" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkReport} />
        </marker>
      </defs>

      {/* Top arcs: restart & role loop */}
      <path d="M 223 86 V 42 H 76 V 84" className={s.seqMuted} markerEnd="url(#fsm-m)" />
      <text x="150" y="34" textAnchor="middle" fontSize="10" className={s.svgMuted}>
        restart (max 1 · clock continues)
      </text>

      <path d="M 352 80 V 42 H 434 V 78" className={s.wireLive} markerEnd="url(#fsm-l)" />
      <text x="393" y="34" textAnchor="middle" fontSize="10" fontWeight="600" className={s.svgAccent}>
        probe · explain · reframe · repeat
      </text>

      {/* Skip intro arc below */}
      <path d="M 76 152 V 184 H 393 V 162" className={s.seqMuted} markerEnd="url(#fsm-m)" />
      <text x="234" y="177" textAnchor="middle" fontSize="9.8" className={s.svgMuted}>
        skip intro if remaining &lt; 45 s × (core + 1)
      </text>

      {/* Phases */}
      {phases.map((p, i) => {
        const y = p.accent ? 80 : 86;
        const h = p.accent ? 78 : 66;
        return (
          <g key={p.title}>
            <rect
              x={p.x}
              y={y}
              width={p.w}
              height={h}
              rx="8"
              className={p.accent ? s.boxAccent : p.end ? s.boxMuted : s.boxBase}
            />
            <text x={p.x + p.w / 2} y={y + h / 2 - 4} textAnchor="middle" fontSize="12.2" fontWeight="600" className={s.svgInk}>
              {p.title}
            </text>
            <text x={p.x + p.w / 2} y={y + h / 2 + 13} textAnchor="middle" fontSize="10.2" className={p.accent ? s.svgAccent : s.svgMuted}>
              {p.sub}
            </text>
            {i < phases.length - 1 && (
              <line
                x1={p.x + p.w}
                y1="119"
                x2={phases[i + 1].x - 2}
                y2="119"
                className={s.wireLive}
                markerEnd="url(#fsm-l)"
              />
            )}
          </g>
        );
      })}

      {/* Global exit rail */}
      <path d="M 20 212 H 1002 V 154" className={s.wireWarn} markerEnd="url(#fsm-w)" />
      <text x="506" y="230" textAnchor="middle" fontSize="10.4" className={s.svgReport}>
        &ldquo;stop&rdquo; or remaining ≤ 0 s from any phase → Closing (timeout on help/repeat never skips)
      </text>
    </svg>
  );
}

export function AdkAgentTreeDiagram() {
  const agents = [
    { x: 28, name: "warmup", sub: "mic check & intro" },
    { x: 184, name: "explain_reframe", sub: "hints & analogies" },
    { x: 340, name: "core", sub: "rubric & probes" },
    { x: 496, name: "explore", sub: "unscored topics" },
    { x: 652, name: "wrap_up", sub: "final corrections" },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 900 }}
      viewBox="0 0 1052 288"
      role="img"
      aria-labelledby="adk-title adk-desc"
    >
      <title id="adk-title">Google ADK agent tree and background adapter</title>
      <desc id="adk-desc">
        ADK Runner wraps App with TurnTracePlugin and root InterviewerAgent(BaseAgent). pre_route runs deterministically
        and delegates to at most one of five LlmAgent sub-agents sharing callbacks and output_schema on Gemini.
        Separately off the live voice path, QuestionAdapter adapts Q2 onward after the introduction finishes.
      </desc>
      <defs>
        <marker id="adk-l" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkLive} />
        </marker>
        <marker id="adk-r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkAdapter} />
        </marker>
      </defs>

      {/* Live runner container */}
      <rect x="14" y="12" width="796" height="264" rx="10" className={s.vmFrame} />
      <text x="30" y="34" fontSize="10.2" fontWeight="600" letterSpacing="0.08em" className={s.svgMuted}>
        LIVE RUNNER · APP + TURNTRACEPLUGIN (≤ 1 LLM CALL / TURN)
      </text>

      {/* Root */}
      <rect x="262" y="50" width="300" height="58" rx="8" className={s.boxAccent} />
      <text x="412" y="75" textAnchor="middle" fontSize="13" fontWeight="600" className={s.svgInk}>
        InterviewerAgent (BaseAgent)
      </text>
      <text x="412" y="94" textAnchor="middle" fontSize="10.4" className={s.svgAccent}>
        pre_route() → instant Event or 1 sub-agent
      </text>

      {/* Fan-out */}
      {agents.map((a) => (
        <g key={a.name}>
          <path d={`M 412 108 V 128 H ${a.x + 70} V 146`} className={s.wireLive} markerEnd="url(#adk-l)" />
          <rect x={a.x} y="148" width="140" height="54" rx="8" className={s.boxBase} />
          <text x={a.x + 70} y="172" textAnchor="middle" fontSize="11.6" fontWeight="600" className={s.svgInk}>
            {a.name}
          </text>
          <text x={a.x + 70} y="189" textAnchor="middle" fontSize="10" className={s.svgMuted}>
            {a.sub}
          </text>
        </g>
      ))}

      {/* Lifecycle bar */}
      <rect x="28" y="218" width="764" height="42" rx="6" className={s.laneHead} />
      <text x="410" y="243" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>
        Static InstructionProvider · before_model_callback · after_model_callback (backup failover) · output_schema (Gemini)
      </text>

      {/* Off-path QuestionAdapter */}
      <rect x="832" y="12" width="206" height="264" rx="10" className={s.vmFrame} />
      <text x="848" y="34" fontSize="10.2" fontWeight="600" letterSpacing="0.08em" className={s.svgMuted}>
        OFF VOICE PATH
      </text>
      <rect x="850" y="58" width="170" height="66" rx="8" className={s.boxReport} />
      <text x="935" y="86" textAnchor="middle" fontSize="12.6" fontWeight="600" className={s.svgInk}>
        QuestionAdapter
      </text>
      <text x="935" y="104" textAnchor="middle" fontSize="10.2" className={s.svgMuted}>
        LlmAgent · writer models
      </text>

      <line x1="935" y1="124" x2="935" y2="152" className={s.wireAdapter} markerEnd="url(#adk-r)" />

      <rect x="850" y="154" width="170" height="106" rx="8" className={s.laneHead} />
      <text x="935" y="177" textAnchor="middle" fontSize="10.8" fontWeight="600" className={s.svgInk}>
        Adapts Q2+ after intro
      </text>
      <text x="935" y="196" textAnchor="middle" fontSize="10" className={s.svgMuted}>English · ≤ 30 words · 1 ?</text>
      <text x="935" y="213" textAnchor="middle" fontSize="10" className={s.svgMuted}>No leaked rubric terms</text>
      <text x="935" y="230" textAnchor="middle" fontSize="10" className={s.svgMuted}>Only applies &gt; current idx</text>
      <text x="935" y="248" textAnchor="middle" fontSize="10" className={s.svgAccent}>0 ms live latency</text>
    </svg>
  );
}

export function EvaluationPipelineDiagram() {
  const stages = [
    { x: 20, title: "Call ends", sub: "Postgres pending" },
    { x: 230, title: "Lease & enqueue", sub: "SKIP LOCKED → Redis" },
    { x: 440, title: "Celery worker", sub: "common role · ≤ 3 tries" },
    { x: 650, title: "Quote & 2nd pass", sub: "verbatim + skipped pts" },
    { x: 860, title: "Human review", sub: "Advance / Reject" },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 820 }}
      viewBox="0 0 1052 132"
      role="img"
      aria-labelledby="eval-title eval-desc"
    >
      <title id="eval-title">Post-call evaluation pipeline</title>
      <desc id="eval-desc">
        Five sequential stages: Call ends marks the report pending in Postgres, the dispatcher leases the row and
        enqueues it into Redis, Celery evaluates only common role criteria with up to 3 retries, quotes are checked
        verbatim with a second reading for skipped points, and a human recruiter records the final decision.
      </desc>
      <defs>
        <marker id="ev-r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" className={s.mkReport} />
        </marker>
      </defs>

      {stages.map((st, i) => (
        <g key={st.title}>
          <rect
            x={st.x}
            y="26"
            width="172"
            height="72"
            rx="8"
            className={i === stages.length - 1 ? s.boxAccent : s.boxReport}
          />
          <text x={st.x + 86} y="57" textAnchor="middle" fontSize="12.4" fontWeight="600" className={s.svgInk}>
            {st.title}
          </text>
          <text x={st.x + 86} y="76" textAnchor="middle" fontSize="10.4" className={s.svgMuted}>
            {st.sub}
          </text>
          {i < stages.length - 1 && (
            <line
              x1={st.x + 172}
              y1="62"
              x2={stages[i + 1].x - 2}
              y2="62"
              className={s.wireReport}
              markerEnd="url(#ev-r)"
            />
          )}
        </g>
      ))}
    </svg>
  );
}
