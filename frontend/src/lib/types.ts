export interface QuestionDraft {
  criterion: string;
  text: string;
  expectation: string;
}

export interface RoleSummary {
  id: number;
  token: string;
  title: string;
  duration_minutes: number;
  question_count: number;
  interview_count: number;
  created_at: string;
}

/** What a candidate may see about a role. */
export interface PublicRole {
  title: string;
  duration_minutes: number;
  question_count: number;
  /** Set only on an invite link. */
  candidate_name?: string;
  used?: boolean;
}

export type InterviewStatus = "listening" | "thinking" | "speaking" | "connecting" | "ending";

export type Speaker = "interviewer" | "candidate";

/** Where the wait went between the candidate's last word and the interviewer's first audio, measured
 * on the server: network time to the browser and to the speech services is not included. */
export interface Latency {
  silenceMs: number;
  sttMs: number;
  waitMs: number;
  thinkMs: number;
  speakMs: number;
  totalMs: number;
}

export type LatencyStage = Exclude<keyof Latency, "totalMs">;

export interface TurnTrace {
  node: string;
  model: string | null;
  modelMs: number;
  tokens: number | null;
  routerHit: boolean;
  fallback: boolean;
}

export interface Turn {
  id: string;
  speaker: Speaker;
  /** Seconds from the start of the interview. */
  at: number;
  text: string;
  /** Candidate turns only: what the answer was doing, from the analysis. */
  intent?: string;
  /** Interviewer replies only, when the reply was heard. */
  latency?: Latency;
  /** Interviewer replies only: ADK node/model execution trace. */
  trace?: TurnTrace;
}

export interface Responsiveness {
  replies: number;
  medianMs: number;
  slowestMs: number;
  /** Median of each stage. */
  stagesMs: Record<LatencyStage, number>;
  traces?: (TurnTrace & { at: number; totalMs?: number | null })[];
}

export interface Evidence {
  turnId: string;
  /** Must appear word for word inside the turn's text. */
  quote: string;
}

export type Rating = "mixed" | "met" | "partial" | "incorrect" | "not_assessed";

export interface CriterionResult {
  supplemental?: boolean;
  hintUsed?: boolean;
  reframed?: boolean;
  skipped?: boolean;
  askedAs?: string | null;
  advancedQuestions?: (Evidence & { depth: string })[];
  id: string;
  name: string;
  expectation: string;
  /** What the evaluator asks the recruiter to check for themselves. */
  note?: string | null;
  points?: { label: string; result: string; reason: string; evidence: Evidence | null }[];
  rating: Rating;
  reasoning: string;
  evidence: Evidence[];
}

export interface HiringDecision {
  outcome: "Advance" | "Reject";
  note: string;
}

export interface Review {
  /** Written after the call; absent if the analysis could not be produced. */
  reportStatus?: "pending" | "running" | "completed" | "failed";
  analysisModel?: string | null;
  summary?: string | null;
  id?: string;
  decision?: HiringDecision | null;
  role: string;
  candidate: string;
  email?: string | null;
  durationSeconds: number;
  criteria: CriterionResult[];
  rubricCoverage?: { supported: number; partial: number; incorrect: number; unresolved: number; total: number; coveragePercent: number | null; demonstratedPercent: number | null } | null;
  strengthsHighlights?: { source: "intro" | "explore"; turnId: string; quote: string }[];
  transcript: Turn[];
  responsiveness?: Responsiveness | null;
}
