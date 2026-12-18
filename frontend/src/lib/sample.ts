import type { Review } from "./types";

export const sampleReview: Review = {
  role: "Backend Engineer",
  candidate: "Sample candidate",
  durationSeconds: 742,
  criteria: [
    {
      id: "authz",
      name: "Authorization reasoning",
      expectation: "Separates proving identity from checking current permission.",
      rating: "met",
      reasoning: "Corrected an earlier statement and explained that the role is read from the database per request.",
      evidence: [
        { turnId: "t2", quote: "the JWT only had the user ID" },
        { turnId: "t4", quote: "the next protected request is denied" },
      ],
    },
    {
      id: "tradeoffs",
      name: "Performance trade-offs",
      expectation: "Names the cost of a per-request lookup and one way to reduce it.",
      rating: "partial",
      reasoning: "Suggested caching but did not say how a revoked role would leave the cache.",
      evidence: [{ turnId: "t6", quote: "I would cache the role for a minute" }],
    },
    {
      id: "failures",
      name: "Failure handling",
      expectation: "Says what the service does when the database is unavailable.",
      rating: "not_assessed",
      reasoning: "The interview ended before this was asked.",
      evidence: [],
    },
  ],
  transcript: [
    { id: "t1", speaker: "interviewer", at: 21, text: "How did your service know what a user was allowed to do?" },
    {
      id: "t2",
      speaker: "candidate",
      at: 34,
      text: "The role was in the JWT. Actually no, the JWT only had the user ID. The server looked up the role in the database on each request.",
    },
    {
      id: "t3",
      speaker: "interviewer",
      at: 58,
      text: "If the token is still valid but the role is revoked, what happens on the next request?",
    },
    {
      id: "t4",
      speaker: "candidate",
      at: 71,
      text: "The token still proves who they are, but the role lookup fails, so the next protected request is denied.",
    },
    { id: "t5", speaker: "interviewer", at: 96, text: "What does that lookup cost you, and what would you change?" },
    {
      id: "t6",
      speaker: "candidate",
      at: 109,
      text: "It adds a query to every request. I would cache the role for a minute if it got slow.",
    },
  ],
};
