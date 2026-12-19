// The sample interview shown on the landing page.
export const QUESTION = "How did your service know what a user was allowed to do?";
export const ANSWER = "The token only had the user ID. The server looked up the role on every request.";

export interface Finding {
  question: string;
  before: string;
  quote: string;
  after: string;
  criterion: string;
  rating: "met" | "partial";
  label: string;
  reason: string;
}

export const FINDINGS: Finding[] = [
  {
    question: "How did your service know what a user was allowed to do?",
    before: "The role was in the JWT. Actually no, ",
    quote: "the JWT only had the user ID",
    after: ". The server read the role from the database each time.",
    criterion: "Authorization reasoning",
    rating: "met",
    label: "Met",
    reason: "Separates proving who someone is from checking what they may do.",
  },
  {
    question: "The token is still valid but the role is revoked. What happens?",
    before: "The token still proves who they are, but the lookup fails, so ",
    quote: "the next protected request is denied",
    after: ".",
    criterion: "Revocation",
    rating: "met",
    label: "Met",
    reason: "States what happens to a live token once the role is gone.",
  },
  {
    question: "With a cache in front, how soon does a revoked role stop working?",
    before: "Hmm. Only when the entry expires, ",
    quote: "I had not thought about clearing it",
    after: ".",
    criterion: "Performance trade-offs",
    rating: "partial",
    label: "Partly met",
    reason: "Suggests a cache, but not how revocation reaches it.",
  },
];
