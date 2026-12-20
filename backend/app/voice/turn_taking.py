"""How long to wait after a transcript before treating the candidate's turn as finished.

The recogniser ends a segment after a short silence (250 ms), so one answer often arrives in pieces.
A fixed wait either cuts people off mid-thought or makes every reply slow. Instead the wait depends on
how the speech so far ends: "I checked the logs first and then" is clearly unfinished, so the interviewer
waits much longer than after "so I closed the incident".

Punctuation from the recogniser is not trusted on its own: it returned "I check the logs first and then."
with a full stop (docs/providers.md). The last words decide.
"""

import re

# Long enough to be hidden behind the model call that starts when the transcript arrives (about 1 s),
# so a finished-sounding answer costs nothing extra, while a pause after a full sentence is still allowed.
FINISHED_SECONDS = 0.8
# A thinking pause after "and then" or "um" is normal. Replying into it would cut the candidate off.
UNFINISHED_SECONDS = 3.5
# Someone in the middle of a long answer pauses between sentences to think of the next one.
LONG_ANSWER_WORDS = 12
LONG_ANSWER_SECONDS = 2.0
# Two or three words are more often the start of an answer ("I introduced.") than all of it, and ending
# the turn there makes the interviewer talk over the rest.
FRAGMENT_WORDS = 3
FRAGMENT_SECONDS = 2.5
# Except these, which are whole replies on their own.
SHORT_REPLIES = frozenset("yes yeah yep no nope ok okay sure ready i am don't know haan nahi ji pata skip repeat please".split())  # noqa: SIM905

# Words a sentence does not end on, in English and in the Hindi-English mix the recogniser returns.
# Space-separated strings keep each group on one readable line.
CONJUNCTIONS = "and but so or because then also which that if when while".split()  # noqa: SIM905
FILLERS = "um umm uh uhh hmm er erm like basically actually means".split()  # noqa: SIM905
NEEDS_AN_OBJECT = "the a an to of with for in on at from by into about".split()  # noqa: SIM905
NEEDS_A_VERB = "i we my our is was were are be will would should could can".split()  # noqa: SIM905
HINGLISH = "aur toh ki ke ka ko se mein par lekin kyunki ya phir matlab jaise jab agar".split()  # noqa: SIM905
UNFINISHED_ENDINGS = frozenset(CONJUNCTIONS + FILLERS + NEEDS_AN_OBJECT + NEEDS_A_VERB + HINGLISH)
_WORDS = re.compile(r"[\w']+")


_INCOMPLETE_CLAUSE = re.compile(
    r"(?:^|\s)(?:yeah|so|well|basically|actually)(?:[ ,]+(?:so|if|when|because|the|a|an|user|person|system)){1,4}[.…]*$",
    re.IGNORECASE,
)


def sounds_unfinished(text: str) -> bool:
    stripped = text.rstrip()
    if stripped.endswith((",", "..", "...", "…", "-", "–", "—")):
        return True
    if _INCOMPLETE_CLAUSE.search(stripped):
        return True
    words = _WORDS.findall(stripped.casefold())
    return not words or words[-1] in UNFINISHED_ENDINGS


def wait_seconds(text: str) -> float:
    if sounds_unfinished(text):
        return UNFINISHED_SECONDS
    words = _WORDS.findall(text.casefold())
    if len(words) <= FRAGMENT_WORDS and not SHORT_REPLIES.issuperset(words):
        return FRAGMENT_SECONDS
    return LONG_ANSWER_SECONDS if len(words) > LONG_ANSWER_WORDS else FINISHED_SECONDS
