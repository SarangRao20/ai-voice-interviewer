import s from "./architecture.module.css";

/**
 * Five hand-written inline SVGs styled strictly via CSS classes in architecture.module.css
 * so both pale-sage light mode and matte-graphite dark mode repaint instantaneously.
 * Subtle flow animations honor `prefers-reduced-motion: reduce`.
 */

export function SystemMapDiagram() {
  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 960 }}
      viewBox="0 0 1120 480"
      role="img"
      aria-labelledby="sysmap-title sysmap-desc"
    >
      <title id="sysmap-title">System architecture map</title>
      <desc id="sysmap-desc">
        Candidate and recruiter browsers connect through Caddy over HTTPS and WebSocket to Next.js and FastAPI.
        FastAPI connects to Gnani STT and TTS for live audio, Google ADK calling Groq and Gemini models with
        circular API key rotation, PostgreSQL for durable checkpoints and evidence, and Redis for sessions,
        sign-in limits and the report queue. A Celery worker consumes report jobs from Redis and writes verified
        findings back to PostgreSQL.
      </desc>
      <defs>
        <marker id="arr-web" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerWeb} />
        </marker>
        <marker id="arr-live" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerLive} />
        </marker>
        <marker id="arr-report" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerReport} />
        </marker>
      </defs>

      <rect x="250" y="34" width="530" height="412" rx="14" className={s.svgFrame} />
      <text x="270" y="58" fontSize="11" fontWeight="600" className={s.svgMuted} letterSpacing="0.06em">
        SINGLE VM · DOCKER COMPOSE
      </text>
      <text x="844" y="58" fontSize="11" fontWeight="600" className={s.svgMuted} letterSpacing="0.06em">
        EXTERNAL PROVIDERS
      </text>

      {/* Nodes */}
      <g className={s.svgNode}>
        <rect x="28" y="96" width="164" height="72" rx="10" className={s.svgPanelAccent} />
        <circle cx="44" cy="112" r="4" className={`${s.markerLive} ${s.pulseDot}`} />
        <text x="110" y="126" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Candidate browser</text>
        <text x="110" y="146" textAnchor="middle" fontSize="11" className={s.svgMuted}>16 kHz PCM + playback</text>
      </g>
      <g className={s.svgNode}>
        <rect x="28" y="218" width="164" height="72" rx="10" className={s.svgPanel} />
        <text x="110" y="248" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Recruiter browser</text>
        <text x="110" y="268" textAnchor="middle" fontSize="11" className={s.svgMuted}>Roles, links &amp; review</text>
      </g>
      <g className={s.svgNode}>
        <rect x="274" y="152" width="106" height="86" rx="10" className={s.svgPanel} />
        <text x="327" y="188" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Caddy</text>
        <text x="327" y="207" textAnchor="middle" fontSize="11" className={s.svgMuted}>Auto HTTPS</text>
        <text x="327" y="222" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>&amp; proxy</text>
      </g>
      <g className={s.svgNode}>
        <rect x="434" y="84" width="150" height="66" rx="10" className={s.svgPanel} />
        <text x="509" y="112" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Next.js 16</text>
        <text x="509" y="131" textAnchor="middle" fontSize="11" className={s.svgMuted}>React 19 · TS · CSS</text>
      </g>
      <g className={s.svgNode}>
        <rect x="434" y="184" width="150" height="88" rx="10" className={s.svgPanelAccent} />
        <text x="509" y="216" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>FastAPI API</text>
        <text x="509" y="235" textAnchor="middle" fontSize="11" className={s.svgMuted}>Python 3.13 · asyncpg</text>
        <text x="509" y="252" textAnchor="middle" fontSize="10.2" className={s.svgAccentText}>ADK tree + TracePlugin</text>
      </g>
      <g className={s.svgNode}>
        <rect x="274" y="346" width="170" height="74" rx="10" className={s.svgPanel} />
        <text x="359" y="376" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>PostgreSQL</text>
        <text x="359" y="396" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>Roles, JSONB checkpoints,</text>
        <text x="359" y="410" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>evidence &amp; decisions</text>
      </g>
      <g className={s.svgNode}>
        <rect x="478" y="346" width="128" height="74" rx="10" className={s.svgPanel} />
        <text x="542" y="376" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Redis</text>
        <text x="542" y="396" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>Sessions, rate limits,</text>
        <text x="542" y="410" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>report queue &amp; CV cache</text>
      </g>
      <g className={s.svgNode}>
        <rect x="634" y="346" width="128" height="74" rx="10" className={s.svgPanelReport} />
        <text x="698" y="376" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Celery worker</text>
        <text x="698" y="396" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>Evaluation reports</text>
        <text x="698" y="410" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>up to 3 attempts</text>
      </g>
      <g className={s.svgNode}>
        <rect x="844" y="84" width="248" height="74" rx="10" className={s.svgPanelAccent} />
        <text x="968" y="114" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Gnani STT (streaming)</text>
        <text x="968" y="134" textAnchor="middle" fontSize="11" className={s.svgMuted}>prisma-v3.0 · indic-auto · 250 ms</text>
      </g>
      <g className={s.svgNode}>
        <rect x="844" y="182" width="248" height="74" rx="10" className={s.svgPanelAccent} />
        <text x="968" y="212" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>Gnani TTS (streaming)</text>
        <text x="968" y="232" textAnchor="middle" fontSize="11" className={s.svgMuted}>timbre-v3.0 · Sunaina · en-IN</text>
      </g>
      <g className={s.svgNode}>
        <rect x="844" y="280" width="248" height="92" rx="10" className={s.svgPanel} />
        <text x="968" y="310" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>LLMs via Google ADK</text>
        <text x="968" y="331" textAnchor="middle" fontSize="10.8" className={s.svgMuted}>Live: Qwen → gpt-oss (Groq) → Gemini</text>
        <text x="968" y="349" textAnchor="middle" fontSize="10.8" className={s.svgMuted}>Reports &amp; Adapter: Gemini → Groq</text>
        <text x="968" y="365" textAnchor="middle" fontSize="10.2" className={s.svgGoodText}>Circular round-robin key ring (401/403/429)</text>
      </g>

      {/* WEB flow */}
      <g className={s.flowGroup} data-group="web">
        <path d="M 192 254 L 274 214" className={`${s.flowWeb} ${s.flowPacketWeb}`} markerEnd="url(#arr-web)" />
        <text x="220" y="254" fontSize="10.5" className={s.svgMuted}>HTTPS</text>
        <path d="M 380 176 L 434 126" className={`${s.flowWeb} ${s.flowPacketWeb}`} markerEnd="url(#arr-web)" />
        <text x="386" y="138" fontSize="10.5" className={s.svgMuted}>pages</text>
        <path d="M 380 202 L 434 218" className={`${s.flowWeb} ${s.flowPacketWeb}`} markerEnd="url(#arr-web)" />
        <text x="394" y="199" fontSize="10.5" className={s.svgMuted}>/api</text>
      </g>

      {/* LIVE CALL flow */}
      <g className={s.flowGroup} data-group="live">
        <path d="M 192 132 L 274 176" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#arr-live)" markerStart="url(#arr-live)" />
        <text x="206" y="128" fontSize="10.5" fontWeight="600" className={s.svgAccentText}>WS /ws</text>
        <path d="M 380 192 L 434 232" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#arr-live)" markerStart="url(#arr-live)" />
        <path d="M 584 206 L 844 122" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#arr-live)" markerStart="url(#arr-live)" />
        <text x="692" y="148" fontSize="10.5" className={s.svgAccentText}>32 ms PCM / segments</text>
        <path d="M 584 224 L 844 219" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#arr-live)" markerStart="url(#arr-live)" />
        <text x="698" y="212" fontSize="10.5" className={s.svgAccentText}>text / audio chunks</text>
        <path d="M 584 248 L 844 316" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#arr-live)" />
        <text x="682" y="274" fontSize="10.5" className={s.svgAccentText}>1 node call (≤ 4 s)</text>
        <path d="M 480 272 L 386 346" className={s.flowLive} markerEnd="url(#arr-live)" markerStart="url(#arr-live)" />
        <text x="378" y="308" fontSize="10.5" className={s.svgAccentText}>checkpoints</text>
      </g>

      {/* REPORT flow */}
      <g className={s.flowGroup} data-group="report">
        <path d="M 518 272 L 538 346" className={`${s.flowReport} ${s.flowPacketReport}`} markerEnd="url(#arr-report)" />
        <text x="536" y="313" fontSize="10.5" className={s.svgReportText}>enqueue id</text>
        <path d="M 606 383 L 634 383" className={`${s.flowReport} ${s.flowPacketReport}`} markerEnd="url(#arr-report)" />
        <path d="M 762 383 L 844 344" className={`${s.flowReport} ${s.flowPacketReport}`} markerEnd="url(#arr-report)" />
        <path d="M 698 420 L 698 438 L 359 438 L 359 420" className={`${s.flowReport} ${s.flowPacketReport}`} markerEnd="url(#arr-report)" />
        <text x="528" y="456" textAnchor="middle" fontSize="10.5" className={s.svgReportText}>
          verified findings + summary written to Postgres
        </text>
      </g>
    </svg>
  );
}

export function OneTurnSequenceDiagram() {
  const lanes = [
    { x: 92, label: "Browser" },
    { x: 274, label: "Voice session" },
    { x: 456, label: "Gnani STT" },
    { x: 638, label: "Router & ADK" },
    { x: 820, label: "Engine & DB" },
    { x: 1002, label: "Gnani TTS" },
  ];

  const steps: Array<{
    y: number;
    from: number;
    to: number;
    label: string;
    note?: string;
    live?: boolean;
    dashed?: boolean;
  }> = [
    { y: 86, from: 0, to: 1, label: "1. 16 kHz PCM in 32 ms frames", live: true },
    { y: 120, from: 1, to: 2, label: "2. Forward 1024 B frames; close after 250 ms silence", live: true },
    { y: 158, from: 2, to: 1, label: "3. Segment arrives → start speculative draft", dashed: true },
    { y: 196, from: 1, to: 3, label: "4. InterviewerAgent.pre_route() (0 ms)", note: "no LLM on hit" },
    { y: 236, from: 1, to: 3, label: "5. Delegate to 1 phase LlmAgent (≤ 4 s + backups)", live: true },
    { y: 276, from: 3, to: 4, label: "6. after_model_callback: parse, interpret() & quotes" },
    { y: 314, from: 4, to: 4, label: "7. engine.next_move(): clock, limits & phase rules" },
    { y: 354, from: 4, to: 1, label: "8. Cleanup drops bare fragments & repeated lines" },
    { y: 394, from: 1, to: 4, label: "9. Checkpoint turn + progress to Postgres", live: true },
    { y: 432, from: 1, to: 5, label: "9b. Stream text (fixed lines reuse prepared audio)", live: true },
    { y: 470, from: 5, to: 0, label: "10. Streamed audio (barge-in stops reply at 0.6 s)", live: true },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 960 }}
      viewBox="0 0 1120 555"
      role="img"
      aria-labelledby="turn-title turn-desc"
    >
      <title id="turn-title">One spoken turn from microphone to audio playback</title>
      <desc id="turn-desc">
        Sequence of 11 steps for one turn: 32 ms PCM frames reach Gnani STT (250 ms silence threshold).
        A speculative draft starts while waiting 0.8 to 3.5 s for the turn to end. pre_route runs in 0 ms
        inside InterviewerAgent, otherwise exactly one phase LlmAgent runs with a 4 s budget, callbacks,
        output_schema, and backup models. Findings pass quote and negation checks, engine.next_move applies
        limits, cleanup removes fragments, Postgres checkpoints, and Gnani TTS streams audio.
      </desc>
      <defs>
        <marker id="t-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerWeb} />
        </marker>
        <marker id="t-arr-acc" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerLive} />
        </marker>
      </defs>

      {lanes.map((lane) => (
        <g key={lane.label}>
          <rect x={lane.x - 74} y="18" width="148" height="36" rx="8" className={s.svgStrip} />
          <text x={lane.x} y="41" textAnchor="middle" fontSize="12.5" fontWeight="600" className={s.svgText}>
            {lane.label}
          </text>
          <line x1={lane.x} y1="54" x2={lane.x} y2="508" className={s.svgGuide} />
        </g>
      ))}

      <rect x="202" y="168" width="144" height="22" rx="4" className={s.svgPanelWarn} />
      <text x="274" y="183" textAnchor="middle" fontSize="10" fontWeight="600" className={s.svgReportText}>
        wait 0.8 / 2.0 / 2.5 / 3.5 s
      </text>

      {steps.map((step) => {
        const x1 = lanes[step.from].x;
        const x2 = lanes[step.to].x;
        const cls = step.live ? `${s.flowLive} ${s.flowPacketLive}` : step.dashed ? s.flowMuted : s.flowWeb;
        const marker = step.live ? "url(#t-arr-acc)" : "url(#t-arr)";
        const midX = step.from === step.to ? x1 + 92 : (x1 + x2) / 2;
        return (
          <g key={step.label}>
            {step.from === step.to ? (
              <path
                d={`M ${x1} ${step.y - 8} L ${x1 + 36} ${step.y - 8} L ${x1 + 36} ${step.y + 8} L ${x1 + 4} ${step.y + 8}`}
                className={s.flowWeb}
                markerEnd={marker}
              />
            ) : (
              <line x1={x1} y1={step.y} x2={x2} y2={step.y} className={cls} markerEnd={marker} />
            )}
            <rect
              x={midX - Math.min(200, step.label.length * 3.15 + 10)}
              y={step.y - 22}
              width={Math.min(400, step.label.length * 6.3 + 20)}
              height="18"
              rx="3"
              className={s.svgLabelBg}
            />
            <text x={midX} y={step.y - 9} textAnchor="middle" fontSize="10.8" className={s.svgText}>
              {step.label}
            </text>
            {step.note && (
              <text x={midX + 188} y={step.y - 9} fontSize="9.8" className={s.svgMuted}>
                ({step.note})
              </text>
            )}
          </g>
        );
      })}

      <rect x="28" y="514" width="520" height="28" rx="6" className={s.svgStrip} />
      <text x="288" y="532" textAnchor="middle" fontSize="10.8" className={s.svgMuted}>
        0.4 s without a decision → neutral filler (&quot;Okay.&quot;) · 0.6 s speech interrupts reply
      </text>

      <rect x="564" y="514" width="528" height="28" rx="6" className={s.svgStrip} />
      <text x="828" y="532" textAnchor="middle" fontSize="10.8" className={s.svgMuted}>
        11. TurnTracePlugin + latency saved: node · model · modelMs · tokens · fallback
      </text>
    </svg>
  );
}

export function StateMachineDiagram() {
  const phases = [
    { x: 24, y: 120, w: 120, h: 66, title: "Mic check", sub: "ready?" },
    { x: 174, y: 120, w: 132, h: 66, title: "Introduction", sub: "never scored" },
    { x: 336, y: 108, w: 168, h: 90, title: "Role questions", sub: "same rubric per role", accent: true },
    { x: 534, y: 120, w: 136, h: 66, title: "Resume (opt.)", sub: "0–2 questions" },
    { x: 700, y: 120, w: 146, h: 66, title: "Explore strengths", sub: "unscored · ≥ 90 s" },
    { x: 876, y: 120, w: 112, h: 66, title: "Wrap-up", sub: "≥ 60 s left" },
    { x: 1018, y: 120, w: 86, h: 66, title: "Closing", sub: "end call", dark: true },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 960 }}
      viewBox="0 0 1124 388"
      role="img"
      aria-labelledby="fsm-title fsm-desc"
    >
      <title id="fsm-title">Interview phase state machine and per-question limits</title>
      <desc id="fsm-desc">
        Phases move left to right: Mic check, Introduction (never scored), Role questions, optional Resume questions,
        Explore strengths (unscored, needs at least 90 s left, max 3 topics, stops after 2 empty topics), Wrap-up
        (needs at least 60 s left), and Closing. Stop or time expiry goes straight to Closing from any phase.
      </desc>
      <defs>
        <marker id="fsm-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerLive} />
        </marker>
        <marker id="fsm-arr-warn" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerWarn} />
        </marker>
        <marker id="fsm-arr-muted" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerWeb} />
        </marker>
      </defs>

      <path d="M 240 120 L 240 68 L 84 68 L 84 118" className={s.flowMuted} markerEnd="url(#fsm-arr-muted)" />
      <text x="162" y="59" textAnchor="middle" fontSize="10.5" className={s.svgMuted}>
        restart (max 1 · clock keeps running)
      </text>

      <path d="M 84 186 L 84 222 L 420 222 L 420 200" className={s.flowMuted} markerEnd="url(#fsm-arr-muted)" />
      <text x="252" y="216" textAnchor="middle" fontSize="10.2" className={s.svgMuted}>
        skip intro if remaining &lt; 45 s × (core + 1)
      </text>

      {phases.map((p) => (
        <g key={p.title} className={s.svgNode}>
          <rect
            x={p.x}
            y={p.y}
            width={p.w}
            height={p.h}
            rx="10"
            className={p.dark ? s.svgPanelDark : p.accent ? s.svgPanelAccent : s.svgPanel}
          />
          <text x={p.x + p.w / 2} y={p.y + p.h / 2 - 4} textAnchor="middle" fontSize="12.5" fontWeight="600" className={s.svgText}>
            {p.title}
          </text>
          <text x={p.x + p.w / 2} y={p.y + p.h / 2 + 14} textAnchor="middle" fontSize="10.3" className={p.accent ? s.svgAccentText : s.svgMuted}>
            {p.sub}
          </text>
        </g>
      ))}

      <line x1="144" y1="153" x2="172" y2="153" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#fsm-arr)" />
      <text x="158" y="144" textAnchor="middle" fontSize="9.5" className={s.svgMuted}>ready</text>
      <line x1="306" y1="153" x2="334" y2="153" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#fsm-arr)" />
      <line x1="504" y1="153" x2="532" y2="153" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#fsm-arr)" />
      <line x1="670" y1="153" x2="698" y2="153" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#fsm-arr)" />
      <line x1="846" y1="153" x2="874" y2="153" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#fsm-arr)" />
      <line x1="988" y1="153" x2="1016" y2="153" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#fsm-arr)" />

      <path d="M 380 108 L 380 68 L 462 68 L 462 106" className={`${s.flowLive} ${s.flowPacketLive}`} markerEnd="url(#fsm-arr)" />
      <text x="421" y="59" textAnchor="middle" fontSize="10.2" fontWeight="600" className={s.svgAccentText}>
        probe · explain · reframe · repeat · wait
      </text>

      <text x="773" y="205" textAnchor="middle" fontSize="10" className={s.svgMuted}>≤ 3 topics · stop after 2 empty</text>
      <text x="773" y="219" textAnchor="middle" fontSize="10" className={s.svgMuted}>≤ 3 follow-ups / topic</text>

      <path d="M 24 252 L 1061 252 L 1061 188" className={s.flowWarn} markerEnd="url(#fsm-arr-warn)" />
      <text x="530" y="270" textAnchor="middle" fontSize="10.6" fontWeight="600" className={s.svgWarnText}>
        &quot;stop&quot; or remaining ≤ 0 s from any phase → Closing (timeout on help/repeat never skips)
      </text>

      <rect x="24" y="290" width="1080" height="80" rx="10" className={s.svgStrip} />
      <text x="44" y="313" fontSize="11.2" fontWeight="600" className={s.svgText} letterSpacing="0.03em">
        PER-QUESTION LIMITS (ENFORCED IN engine.py)
      </text>
      <text x="44" y="335" fontSize="11" className={s.svgMuted}>
        Follow-ups: max 2 (stopped after 2 dry answers or &lt; 30 s left)   ·   Hints (explain): max 1 per question
      </text>
      <text x="44" y="355" fontSize="11" className={s.svgMuted}>
        Reframe: max 1 per question (core text unchanged)   ·   Repeats: 2nd reads question + skip offer, 3rd advances   ·   New question needs ≥ 45 s
      </text>
    </svg>
  );
}

export function AdkAgentTreeDiagram() {
  const nodes = [
    { x: 30, label: "warmup", sub: "mic check & intro" },
    { x: 196, label: "explain_reframe", sub: "hints & analogies" },
    { x: 362, label: "core", sub: "rubric & probes" },
    { x: 528, label: "explore", sub: "unscored strengths" },
    { x: 694, label: "wrap_up", sub: "final corrections" },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 960 }}
      viewBox="0 0 1120 340"
      role="img"
      aria-labelledby="adk-title adk-desc"
    >
      <title id="adk-title">Google ADK agent tree and background adapter</title>
      <desc id="adk-desc">
        Runner wraps App with TurnTracePlugin and root InterviewerAgent(BaseAgent). pre_route runs inside
        _run_async_impl and either emits an instant zero-LLM event or delegates to one of five LlmAgent
        sub-agents (warmup, explain_reframe, core, explore, wrap_up) sharing before_model_callback,
        after_model_callback, output_key, and output_schema on Gemini. Separately after the intro finishes,
        a background QuestionAdapter LlmAgent adapts Q2 onward on the writer model chain with anti-leak checks.
      </desc>
      <defs>
        <marker id="adk-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerLive} />
        </marker>
        <marker id="adk-arr-r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerReport} />
        </marker>
      </defs>

      {/* Runner / App container */}
      <rect x="16" y="18" width="844" height="304" rx="14" className={s.svgFrame} />
      <text x="34" y="42" fontSize="11" fontWeight="600" className={s.svgMuted} letterSpacing="0.06em">
        ADK RUNNER · APP + TURNTRACEPLUGIN (≤ 1 LLM CALL / TURN)
      </text>

      {/* Root agent */}
      <g className={s.svgNode}>
        <rect x="278" y="60" width="320" height="62" rx="10" className={s.svgPanelAccent} />
        <text x="438" y="87" textAnchor="middle" fontSize="13.5" fontWeight="600" className={s.svgText}>InterviewerAgent (BaseAgent)</text>
        <text x="438" y="106" textAnchor="middle" fontSize="10.8" className={s.svgAccentText}>pre_route() in 0 ms → instant Event OR 1 sub-agent</text>
      </g>

      {/* Sub-agent fan-out */}
      {nodes.map((n) => (
        <g key={n.label} className={s.svgNode}>
          <path d={`M 438 122 L 438 148 L ${n.x + 73} 148 L ${n.x + 73} 164`} className={s.flowLive} markerEnd="url(#adk-arr)" />
          <rect x={n.x} y="166" width="146" height="60" rx="10" className={s.svgPanel} />
          <text x={n.x + 73} y="192" textAnchor="middle" fontSize="12.2" fontWeight="600" className={s.svgText}>{n.label}</text>
          <text x={n.x + 73} y="210" textAnchor="middle" fontSize="10.3" className={s.svgMuted}>{n.sub}</text>
        </g>
      ))}

      {/* Shared callbacks bar */}
      <rect x="30" y="246" width="810" height="58" rx="10" className={s.svgStrip} />
      <text x="435" y="270" textAnchor="middle" fontSize="11.2" fontWeight="600" className={s.svgText}>
        Shared ADK lifecycle on every phase LlmAgent
      </text>
      <text x="435" y="289" textAnchor="middle" fontSize="10.4" className={s.svgMuted}>
        InstructionProvider (static rules only) · before_model_callback (cap bg + clock check) · after_model_callback (parse + backup failover) · output_schema
      </text>

      {/* Separate Background QuestionAdapter */}
      <rect x="884" y="18" width="220" height="304" rx="14" className={s.svgFrame} />
      <text x="902" y="42" fontSize="11" fontWeight="600" className={s.svgMuted} letterSpacing="0.06em">
        OFF VOICE PATH
      </text>
      <g className={s.svgNode}>
        <rect x="904" y="72" width="180" height="72" rx="10" className={s.svgPanelReport} />
        <text x="994" y="102" textAnchor="middle" fontSize="12.8" fontWeight="600" className={s.svgText}>QuestionAdapter</text>
        <text x="994" y="121" textAnchor="middle" fontSize="10.4" className={s.svgMuted}>LlmAgent · output_schema</text>
        <text x="994" y="135" textAnchor="middle" fontSize="10.2" className={s.svgReportText}>writer model chain</text>
      </g>
      <line x1="994" y1="144" x2="994" y2="176" className={`${s.flowReport} ${s.flowPacketReport}`} markerEnd="url(#adk-arr-r)" />
      <rect x="904" y="178" width="180" height="126" rx="10" className={s.svgStrip} />
      <text x="994" y="201" textAnchor="middle" fontSize="11" fontWeight="600" className={s.svgText}>Adapts Q2+ after intro</text>
      <text x="994" y="220" textAnchor="middle" fontSize="10.2" className={s.svgMuted}>English · ≤ 30 words · 1 ?</text>
      <text x="994" y="237" textAnchor="middle" fontSize="10.2" className={s.svgMuted}>No leaked rubric terms</text>
      <text x="994" y="254" textAnchor="middle" fontSize="10.2" className={s.svgMuted}>No familiarity questions</text>
      <text x="994" y="271" textAnchor="middle" fontSize="10.2" className={s.svgMuted}>Only applies &gt; current idx</text>
      <text x="994" y="290" textAnchor="middle" fontSize="10" className={s.svgGoodText}>Saved as asked_as · 0 ms live</text>
    </svg>
  );
}

export function EvaluationPipelineDiagram() {
  const boxes = [
    { x: 20, w: 128, title: "Call ends", sub: "Postgres pending" },
    { x: 174, w: 128, title: "API dispatcher", sub: "leases row → Redis" },
    { x: 328, w: 132, title: "Celery worker", sub: "≤ 3 attempts" },
    { x: 486, w: 146, title: "Scope filter", sub: "common role only" },
    { x: 658, w: 158, title: "Verify & 2nd pass", sub: "quotes + skipped pts" },
    { x: 842, w: 132, title: "Mark hints", sub: "(After hint.) tag" },
    { x: 1000, w: 104, title: "Review", sub: "human decides" },
  ];

  return (
    <svg
      className={s.diagram}
      style={{ minWidth: 960 }}
      viewBox="0 0 1124 210"
      role="img"
      aria-labelledby="eval-title eval-desc"
    >
      <title id="eval-title">Post-interview evaluation pipeline</title>
      <desc id="eval-desc">
        After the call ends, Postgres marks the report pending. The API dispatcher leases the row and sends the
        interview ID to Redis. A Celery worker runs up to 3 attempts, keeping only common role turns (excluding
        resume, stretch and explore turns). Each rubric point receives supported, partial, incorrect or unresolved.
        Quotes are checked verbatim against candidate turns, skipped points get a second reading from a different model,
        and answers following a hint are marked. A human recruiter makes the Advance or Reject decision.
      </desc>
      <defs>
        <marker id="ev-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" className={s.markerReport} />
        </marker>
      </defs>

      {boxes.map((b, i) => (
        <g key={b.title} className={s.svgNode}>
          <rect
            x={b.x}
            y="42"
            width={b.w}
            height="72"
            rx="10"
            className={i === boxes.length - 1 ? s.svgPanelAccent : s.svgPanelReport}
          />
          <text x={b.x + b.w / 2} y="73" textAnchor="middle" fontSize="12.2" fontWeight="600" className={s.svgText}>
            {b.title}
          </text>
          <text x={b.x + b.w / 2} y="92" textAnchor="middle" fontSize="10.4" className={s.svgMuted}>
            {b.sub}
          </text>
          {i < boxes.length - 1 && (
            <line
              x1={b.x + b.w}
              y1="78"
              x2={boxes[i + 1].x - 2}
              y2="78"
              className={`${s.flowReport} ${s.flowPacketReport}`}
              markerEnd="url(#ev-arr)"
            />
          )}
        </g>
      ))}

      <rect x="20" y="138" width="1084" height="50" rx="8" className={s.svgStrip} />
      <text x="40" y="160" fontSize="11" className={s.svgMuted}>
        Excluded from common score: intro · resume (section) · optional stretch · explore (x1–x3)  →  shown separately as unscored context
      </text>
      <text x="40" y="177" fontSize="11" className={s.svgMuted}>
        Point verdicts: supported · partial · incorrect · unresolved (&quot;I don&apos;t know&quot; is unresolved, never incorrect)
      </text>
    </svg>
  );
}
