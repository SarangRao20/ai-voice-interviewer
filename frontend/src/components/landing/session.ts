// The sample interview shown on the landing page. Times are seconds into the call.
export interface Turn {
  start: number;
  end: number;
  who: "interviewer" | "candidate";
  text: string;
}

export interface Criterion {
  name: string;
  rating: "met" | "partial";
  label: string;
  reason: string;
  turn: number;
  quote: string;
}

export const LENGTH = 130;

export const TURNS: Turn[] = [
  { start: 0, end: 9, who: "interviewer", text: "How did your service know what a user was allowed to do?" },
  { start: 12, end: 33, who: "candidate", text: "The role was in the JWT. Actually no, the JWT only had the user ID. The server looked up the role in the database on each request." },
  { start: 36, end: 46, who: "interviewer", text: "If the token is still valid but the role is revoked, what happens on the next request?" },
  { start: 49, end: 66, who: "candidate", text: "The token still proves who they are, but the role lookup fails, so the next protected request is denied." },
  { start: 70, end: 78, who: "interviewer", text: "What does that lookup cost you, and what would you change?" },
  { start: 82, end: 103, who: "candidate", text: "It is one query on every request. I would cache the role for a short time, maybe in Redis." },
  { start: 106, end: 114, who: "interviewer", text: "With that cache, how soon does a revoked role stop working?" },
  { start: 117, end: 130, who: "candidate", text: "Hmm. Only when the entry expires, I had not thought about clearing it." },
];

export const CRITERIA: Criterion[] = [
  { name: "Authorization reasoning", rating: "met", label: "Met", reason: "Separates proving identity from checking current permission.", turn: 1, quote: "the JWT only had the user ID" },
  { name: "Revocation", rating: "met", label: "Met", reason: "States what happens to a valid token after the role is removed.", turn: 3, quote: "the next protected request is denied" },
  { name: "Performance trade-offs", rating: "partial", label: "Partly met", reason: "Suggests a cache but not how revocation reaches it.", turn: 7, quote: "I had not thought about clearing it" },
];
