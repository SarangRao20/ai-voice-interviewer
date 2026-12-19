"""Interview rules. Pure functions: no I/O, no model calls, so every rule is unit tested.

The interpreter converts model observations into a proposed move. These rules own the clock, the question order and the probe limits,
and core questions are always spoken word for word, so every candidate for a role faces the same bar.
"""

from dataclasses import replace

from app.interview.domain import Action, Decision, Progress, Proposal, Script

MAX_PROBES_PER_QUESTION = 2
MAX_REPEATS_PER_QUESTION = 1
# No probes in the final stretch: the remaining time goes to questions not yet asked.
PROBE_MIN_SECONDS = 30
# Starting a question that cannot be answered in time helps no one.
NEW_QUESTION_MIN_SECONDS = 45

CLOSING = "That's all my questions. Thank you for your time. The hiring team will review your answers."
TAKE_YOUR_TIME = "Sure, take your time."
# Said to someone who sounds nervous, before carrying on.
REASSURANCE = "No rush, you're doing fine."
# Varied but neutral: they acknowledge an answer without judging it, and the same line repeated three
# times is what makes an interviewer sound like a machine. Fixed per position, so audio can be prepared.
TRANSITIONS = ("Thank you. Next question.", "Thanks. Moving on.", "Alright, here's the next one.")
LAST_TRANSITION = "Thanks. And the last question."


def opening(script: Script) -> Decision:
    minutes = round(script.duration_seconds / 60)
    first = script.questions[0].text
    name = script.candidate.split()[0] if script.candidate.split() else ""
    say = (
        f"Hi{' ' + name if name else ''}, I'm the AI interviewer for the {script.role} role. This takes about {minutes} minutes. "
        f"You can interrupt me or ask me to repeat a question at any time. Here's the first one. {first}"
    )
    return Decision(Action.NEXT_QUESTION, say, Progress(last_asked=first))


def scripted_lines(script: Script) -> list[str]:
    """Every fixed line after the opening, in the order a call can need them."""
    return [_next_question_line(script, index) for index in range(1, len(script.questions))] + [CLOSING]


def _next_question_line(script: Script, index: int) -> str:
    last = index == len(script.questions) - 1
    lead = LAST_TRANSITION if last else TRANSITIONS[(index - 1) % len(TRANSITIONS)]
    return f"{lead} {script.questions[index].text}"


def next_move(script: Script, progress: Progress, proposal: Proposal, elapsed_seconds: float) -> Decision:
    remaining = script.duration_seconds - elapsed_seconds
    action = _allowed_action(script, progress, proposal, remaining)
    overridden = action is not proposal.action

    lead = REASSURANCE if proposal.nervous else proposal.ack
    match action:
        case Action.WAIT:
            return Decision(action, TAKE_YOUR_TIME, progress, overridden)
        case Action.PROBE:
            probe = proposal.probe.strip()
            progress = replace(progress, probes_used=progress.probes_used + 1, last_asked=probe)
            return Decision(action, probe, progress, overridden, lead)
        case Action.REPEAT:
            progress = replace(progress, repeats_used=progress.repeats_used + 1)
            if proposal.rephrase:
                progress = replace(progress, last_asked=proposal.rephrase)
                say = f"Let me put it another way. {proposal.rephrase}"
            elif proposal.clarify:
                say = "I missed that. Could you say it again?"
            else:
                say = f"Sure. {progress.last_asked}"
            return Decision(action, say, progress, overridden)
        case Action.NEXT_QUESTION:
            index = progress.question_index + 1
            question = script.questions[index].text
            progress = Progress(question_index=index, last_asked=question)
            return Decision(action, _next_question_line(script, index), progress, overridden, lead)
        case Action.END:
            return Decision(action, CLOSING, progress, overridden)


def _allowed_action(script: Script, progress: Progress, proposal: Proposal, remaining: float) -> Action:
    action = proposal.action
    if remaining <= 0:
        return Action.END
    if action is Action.PROBE and (
        not proposal.probe.strip()
        # A strong answer earns one harder question, unless the candidate is nervous.
        or (proposal.complete and (progress.probes_used > 0 or proposal.nervous))
        # One follow-up drew nothing out: pressing again would only be grilling.
        or (progress.probes_used > 0 and proposal.coverage == 0)
        or progress.probes_used >= MAX_PROBES_PER_QUESTION
        or remaining
        < PROBE_MIN_SECONDS + NEW_QUESTION_MIN_SECONDS * (len(script.questions) - progress.question_index - 1)
    ):
        action = Action.NEXT_QUESTION
    if action is Action.REPEAT and progress.repeats_used >= MAX_REPEATS_PER_QUESTION:
        action = Action.NEXT_QUESTION
    if action is Action.NEXT_QUESTION and (
        progress.question_index + 1 >= len(script.questions) or remaining < NEW_QUESTION_MIN_SECONDS
    ):
        action = Action.END
    return action
