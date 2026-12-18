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
UNFINISHED_SECONDS = 2.0

# Words a sentence does not end on, in English and in the Hindi-English mix the recogniser returns.
# Space-separated strings keep each group on one readable line.
CONJUNCTIONS = "and but so or because then also which that if when while".split()  # noqa: SIM905
FILLERS = "um umm uh uhh hmm er erm like basically actually means".split()  # noqa: SIM905
NEEDS_AN_OBJECT = "the a an to of with for in on at from by into about".split()  # noqa: SIM905
NEEDS_A_VERB = "i we my our is was were are be will would should could can".split()  # noqa: SIM905
HINGLISH = "aur toh ki ke ka ko se mein par lekin kyunki ya phir matlab jaise jab agar".split()  # noqa: SIM905
UNFINISHED_ENDINGS = frozenset(CONJUNCTIONS + FILLERS + NEEDS_AN_OBJECT + NEEDS_A_VERB + HINGLISH)
_WORDS = re.compile(r"[\w']+")


def sounds_unfinished(text: str) -> bool:
    stripped = text.rstrip()
    if stripped.endswith((",", "...", "…", "-", "–")):
        return True
    words = _WORDS.findall(stripped.casefold())
    return not words or words[-1] in UNFINISHED_ENDINGS


def wait_seconds(text: str) -> float:
    return UNFINISHED_SECONDS if sounds_unfinished(text) else FINISHED_SECONDS
