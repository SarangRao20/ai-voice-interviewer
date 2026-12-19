import styles from "./diagrams.module.css";

type Box = { id: string; x: number; y: number; w: number; h: number; title: string; note?: string; group?: boolean };

const BOXES: Box[] = [
  { id: "candidate", x: 0, y: 40, w: 170, h: 70, title: "Candidate's browser", note: "16 kHz mic, 24 kHz playback" },
  { id: "recruiter", x: 0, y: 250, w: 170, h: 70, title: "Recruiter's browser", note: "roles, reviews, decisions" },
  { id: "caddy", x: 230, y: 145, w: 110, h: 70, title: "Caddy", note: "HTTPS" },
  { id: "next", x: 400, y: 260, w: 150, h: 60, title: "Next.js", note: "pages" },
  { id: "api", x: 400, y: 10, w: 330, h: 220, title: "FastAPI", group: true },
  { id: "session", x: 420, y: 50, w: 140, h: 50, title: "Call session" },
  { id: "turns", x: 420, y: 115, w: 140, h: 50, title: "Turn taking" },
  { id: "agent", x: 575, y: 50, w: 140, h: 50, title: "Interview agent" },
  { id: "engine", x: 575, y: 115, w: 140, h: 50, title: "Engine (rules)" },
  { id: "review", x: 420, y: 175, w: 295, h: 40, title: "Review: quotes checked word for word" },
  { id: "stt", x: 800, y: 0, w: 170, h: 52, title: "Gnani STT", note: "streaming" },
  { id: "tts", x: 800, y: 64, w: 170, h: 52, title: "Gnani TTS", note: "two sockets" },
  { id: "llm", x: 800, y: 128, w: 170, h: 52, title: "Gemini + Evon", note: "via Google ADK" },
  { id: "pg", x: 800, y: 215, w: 170, h: 52, title: "PostgreSQL", note: "checkpoint per turn" },
  { id: "redis", x: 800, y: 279, w: 170, h: 46, title: "Redis", note: "sign-in, rate limits" },
];

const LINKS: { d: string; label?: string; lx?: number; ly?: number }[] = [
  { d: "M170 75 C 205 75, 200 165, 230 170", label: "WebSocket", lx: 178, ly: 62 },
  { d: "M170 285 C 205 285, 200 195, 230 190", label: "HTTPS", lx: 180, ly: 305 },
  { d: "M340 170 L 400 120", label: "/ws, /api", lx: 342, ly: 132 },
  { d: "M340 195 L 400 285", label: "pages", lx: 360, ly: 262 },
  { d: "M730 50 L 800 26" },
  { d: "M730 80 L 800 90" },
  { d: "M730 140 L 800 154" },
  { d: "M730 190 L 800 240" },
  { d: "M730 220 C 760 250, 770 300, 800 302" },
];

export function SystemMap() {
  return (
    <figure className={styles.figure}>
      <div className={styles.scroll}>
        <svg viewBox="-2 -2 976 332" className={styles.svg} role="img" aria-labelledby="map-title map-desc">
          <title id="map-title">What runs where</title>
          <desc id="map-desc">
            Both browsers reach one server through Caddy. Caddy sends pages to Next.js and the WebSocket and API to FastAPI.
            Inside FastAPI, the call session, turn taking, the interview agent and the rules engine run each call. FastAPI
            talks to Gnani speech-to-text, Gnani text-to-speech, Gemini and Gnani Evon through Google ADK, PostgreSQL and Redis.
          </desc>
          {LINKS.map((link) => (
            <g key={link.d}>
              <path d={link.d} className={styles.link} />
              {link.label && (
                <text x={link.lx} y={link.ly} className={styles.linkLabel}>
                  {link.label}
                </text>
              )}
            </g>
          ))}
          {BOXES.map((box) => (
            <g key={box.id}>
              <rect
                x={box.x}
                y={box.y}
                width={box.w}
                height={box.h}
                rx={box.group ? 10 : 6}
                className={box.group ? styles.group : styles.box}
              />
              <text
                x={box.group ? box.x + 14 : box.x + box.w / 2}
                y={box.group ? box.y + 24 : box.y + (box.note ? box.h / 2 - 3 : box.h / 2 + 5)}
                textAnchor={box.group ? "start" : "middle"}
                className={styles.boxTitle}
              >
                {box.title}
              </text>
              {box.note && (
                <text x={box.x + box.w / 2} y={box.y + box.h / 2 + 15} textAnchor="middle" className={styles.boxNote}>
                  {box.note}
                </text>
              )}
            </g>
          ))}
        </svg>
      </div>
      <figcaption>
        One VM runs everything with Docker Compose. A call is one WebSocket to one FastAPI process; that process holds the
        speech sockets for the call and writes a checkpoint to Postgres after every turn.
      </figcaption>
    </figure>
  );
}
