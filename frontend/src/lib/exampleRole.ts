import type { QuestionDraft } from "./types";

/** Prefills the setup form, so a first interview takes one click. */
export const exampleRole = {
  title: "Backend Engineer",
  durationMinutes: 15,
  questions: [
    {
      criterion: "Authorization reasoning",
      text: "In a service you built, how did the server decide what a signed-in user was allowed to do?",
      expectation:
        "Distinguishes identity from current permission.\nExplains what happens to a valid token after role revocation.",
    },
    {
      criterion: "Performance trade-offs",
      text: "That check runs on every request. What does it cost, and how would you reduce that cost?",
      expectation: "Names the per-request cost.\nProposes a way to reduce it.\nExplains how a revoked role leaves the cache.",
    },
    {
      criterion: "Failure handling",
      text: "What should your service do when the database it checks permissions against is unavailable?",
      expectation: "Fails closed for protected actions.\nExplains the user-facing impact and recovery.",
    },
  ] satisfies QuestionDraft[],
};
