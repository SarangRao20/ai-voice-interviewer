import styles from "./diagrams.module.css";

type Node = { id: string; x: number; y: number; w: number; text: string; tone?: "mark" };

const NODES: Node[] = [
  { id: "ask", x: 0, y: 95, w: 150, text: "Ask the question" },
  { id: "listen", x: 200, y: 95, w: 150, text: "Listen to the answer" },
  { id: "model", x: 400, y: 95, w: 170, text: "Model proposes a move", tone: "mark" },
  { id: "rules", x: 620, y: 95, w: 150, text: "Engine checks it" },
  { id: "probe", x: 830, y: 0, w: 140, text: "Follow-up" },
  { id: "repeat", x: 830, y: 62, w: 140, text: "Repeat once" },
  { id: "next", x: 830, y: 128, w: 140, text: "Next question" },
  { id: "end", x: 830, y: 190, w: 140, text: "Close" },
];

const H = 40;

export function QuestionFlow() {
  const mid = (id: string) => NODES.find((n) => n.id === id)!;
  const right = (n: Node) => [n.x + n.w, n.y + H / 2] as const;
  const left = (n: Node) => [n.x, n.y + H / 2] as const;
  const arrow = (a: string, b: string) => {
    const [x1, y1] = right(mid(a));
    const [x2, y2] = left(mid(b));
    const cx = (x1 + x2) / 2;
    return `M${x1} ${y1} C ${cx} ${y1}, ${cx} ${y2}, ${x2 - 6} ${y2}`;
  };
  return (
    <figure className={styles.figure}>
      <div className={styles.scroll}>
        <svg viewBox="-2 -64 976 316" className={styles.svg} role="img" aria-labelledby="flow-title flow-desc">
          <title id="flow-title">How one question is handled</title>
          <desc id="flow-desc">
            The interviewer asks the question and listens. The model reads the answer and proposes a move. The engine checks
            it against fixed limits and picks one of four outcomes: a follow-up (four at most), repeat once, next question, or close. A
            follow-up and a repeat both lead back to listening.
          </desc>
          <defs>
            <marker id="head" viewBox="0 0 8 8" refX="1" refY="4" markerWidth="8" markerHeight="8" orient="auto">
              <path d="M0 0 L8 4 L0 8 z" className={styles.head} />
            </marker>
          </defs>
          {[
            ["ask", "listen"],
            ["listen", "model"],
            ["model", "rules"],
            ["rules", "probe"],
            ["rules", "repeat"],
            ["rules", "next"],
            ["rules", "end"],
          ].map(([a, b]) => (
            <path key={a + b} d={arrow(a, b)} className={styles.link} markerEnd="url(#head)" />
          ))}
          <path d="M900 0 C 900 -40, 275 -40, 275 87" className={styles.back} markerEnd="url(#head)" />
          <text x={590} y={-40} textAnchor="middle" className={styles.linkLabel}>
            after a follow-up or a repeat, listen again
          </text>
          {NODES.map((n) => (
            <g key={n.id}>
              <rect x={n.x} y={n.y} width={n.w} height={H} rx={6} className={n.tone ? styles.mark : styles.box} />
              <text x={n.x + n.w / 2} y={n.y + 25} textAnchor="middle" className={styles.boxTitle}>
                {n.text}
              </text>
            </g>
          ))}
          <text x={620} y={170} className={styles.boxNote}>
            <tspan x={620} dy={0}>a follow-up needs 30 s,</tspan>
            <tspan x={620} dy={17}>plus 45 s for every</tspan>
            <tspan x={620} dy={17}>question still to come</tspan>
            <tspan x={620} dy={17}>no time left: close</tspan>
          </text>
          <text x={400} y={170} className={styles.boxNote}>
            <tspan x={400} dy={0}>supported points, with quotes</tspan>
            <tspan x={400} dy={17}>a suggested move</tspan>
            <tspan x={400} dy={17}>gives up after 4 s</tspan>
          </text>
        </svg>
      </div>
      <figcaption>
        The yellow box is the only step a language model takes. Everything that decides what a candidate experiences, the
        order, the clock and the limits, is ordinary code with unit tests.
      </figcaption>
    </figure>
  );
}
