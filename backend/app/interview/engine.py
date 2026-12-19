"""Interview rules. Pure functions: no I/O, no model calls, so every rule is unit tested.

The interpreter converts model observations into a proposed move. These rules own the clock, the question order and the probe limits,
and core questions are always spoken word for word, so every candidate for a role faces the same bar.
"""

from dataclasses import replace

from app.interview.domain import Action, Decision, Progress, Proposal, Script

# A safety cap. Follow-ups normally stop earlier: when everything is shown, or answers stop adding to it.
MAX_PROBES_PER_QUESTION = 2
# Past this many, a follow-up is only asked while the later questions keep most of their share of the time.
USUAL_PROBES = 1
MAX_DRY_ANSWERS = 2
MAX_REPEATS_PER_QUESTION = 1
# No probes in the final stretch: the remaining time goes to questions not yet asked.
PROBE_MIN_SECONDS = 30
# Starting a question that cannot be answered in time helps no one.
NEW_QUESTION_MIN_SECONDS = 45

INTRODUCTION = "Could you tell me a little about yourself?"
LETS_BEGIN = "Let's begin."
READY = "Are you ready to start?"
INTRODUCE = f"Great. Let's start with you. {INTRODUCTION}"
# Said when the interview moves to another part: their work, their projects, then the role's own questions.
SECTION_LINES = {
    "experience": "So, I can see from your resume that you have some work experience. Let's start there.",
    "project": "Now, let's talk about your projects.",
    "": "Alright, now a few questions on the skills for this role.",
}

CLOSING = "That's all my questions. Thank you for your time. The hiring team will review your answers."
TAKE_YOUR_TIME = "Sure, take your time."
# Said to someone who sounds nervous, before carrying on.
REASSURANCE = "No rush, you're doing fine."
# Varied but neutral: they acknowledge an answer without judging it, and the same line repeated three
# times is what makes an interviewer sound like a machine. Fixed per position, so audio can be prepared.
TRANSITIONS = ("Okay, got it.", "Alright.", "Okay, next one.")
LAST_TRANSITION = "Alright, last one."


def opening(script: Script) -> Decision:
    minutes = round(script.duration_seconds / 60)
    first = script.questions[0].text
    name = script.candidate.split()[0] if script.candidate.split() else ""
    hello = (
        f"Hi{' ' + name if name else ''}, welcome to your interview for the {script.role} role. "
        f"I'm your AI interviewer, and we have about {minutes} minutes. "
        "You can interrupt me or ask me to repeat anything."
    )
    if script.warm_up:
        progress = Progress(introducing=True, awaiting_ready=True, last_asked=READY)
        return Decision(Action.WAIT, f"{hello} {READY}", progress)
    say = f"{hello} Here's the first one. {first}"
    return Decision(Action.NEXT_QUESTION, say, Progress(last_asked=first))


def scripted_lines(script: Script) -> list[str]:
    """Every fixed line after the opening, in the order a call can need them."""
    first = [script.questions[0].text] if script.warm_up else []
    return first + [_next_question_line(script, index) for index in range(1, len(script.questions))] + [CLOSING]


def _next_question_line(script: Script, index: int) -> str:
    question = script.questions[index]
    if question.section != script.questions[index - 1].section:
        lead = SECTION_LINES[question.section]
    elif index == len(script.questions) - 1:
        lead = LAST_TRANSITION
    else:
        lead = TRANSITIONS[(index - 1) % len(TRANSITIONS)]
    return f"{lead} {question.text}"


def next_move(script: Script, progress: Progress, proposal: Proposal, elapsed_seconds: float) -> Decision:
    remaining = script.duration_seconds - elapsed_seconds
    if progress.introducing:
        return _after_introduction(script, progress, proposal, remaining)
    if proposal.assessed:
        progress = replace(
            progress,
            dry_answers=0 if proposal.gained else progress.dry_answers + 1,
            shown=progress.shown | {str(f["point"]): f["result"] for f in proposal.findings},
        )
    action = _allowed_action(script, progress, proposal, remaining)
    overridden = action is not proposal.action

    lead = REASSURANCE if proposal.nervous else proposal.ack
    match action:
        case Action.WAIT:
            return Decision(action, TAKE_YOUR_TIME, progress, overridden)
        case Action.PROBE:
            probe = proposal.probe.strip()
            progress = replace(
                progress,
                probes_used=progress.probes_used + 1,
                last_asked=probe,
                stretched=progress.stretched or _all_shown(progress, proposal),
            )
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


def _after_introduction(script: Script, progress: Progress, proposal: Proposal, remaining: float) -> Decision:
    """Nothing before the first question is scored or probed: first they say they are ready, then they
    introduce themselves."""
    if proposal.action is Action.END or remaining <= 0:
        return Decision(Action.END, CLOSING, progress)
    if proposal.action is Action.WAIT:
        return Decision(Action.WAIT, TAKE_YOUR_TIME, progress)
    if proposal.action is Action.REPEAT and progress.repeats_used < MAX_REPEATS_PER_QUESTION:
        progress = replace(progress, repeats_used=progress.repeats_used + 1)
        return Decision(Action.REPEAT, f"Sure. {progress.last_asked}", progress)
    if progress.awaiting_ready:
        return Decision(Action.WAIT, INTRODUCE, Progress(introducing=True, last_asked=INTRODUCTION))
    first = script.questions[0]
    warmth = REASSURANCE if proposal.nervous else proposal.ack or "Thanks."
    opener = SECTION_LINES[first.section] if first.section else LETS_BEGIN
    return Decision(
        Action.NEXT_QUESTION, first.text, Progress(last_asked=first.text), lead=f"{warmth} {opener}"
    )


def _allowed_action(script: Script, progress: Progress, proposal: Proposal, remaining: float) -> Action:
    action = proposal.action
    if remaining <= 0:
        return Action.END
    if action is Action.PROBE and (
        not proposal.probe.strip()
        # Everything shown earns one harder question, unless the candidate is nervous.
        or (_all_shown(progress, proposal) and (progress.stretched or proposal.nervous))
        # Two answers in a row added nothing: that is their limit, and pressing on would only be grilling.
        or progress.dry_answers >= MAX_DRY_ANSWERS
        or (proposal.nervous and progress.probes_used >= USUAL_PROBES)
        or progress.probes_used >= MAX_PROBES_PER_QUESTION
        or remaining < _time_needed_to_probe(script, progress)
    ):
        action = Action.NEXT_QUESTION
    if action is Action.REPEAT and progress.repeats_used >= MAX_REPEATS_PER_QUESTION:
        action = Action.NEXT_QUESTION
    if action is Action.NEXT_QUESTION and (
        progress.question_index + 1 >= len(script.questions) or remaining < NEW_QUESTION_MIN_SECONDS
    ):
        action = Action.END
    return action


def _all_shown(progress: Progress, proposal: Proposal) -> bool:
    return 0 < proposal.points == len(progress.shown) and set(progress.shown.values()) == {"supported"}


def _time_needed_to_probe(script: Script, progress: Progress) -> float:
    unasked = len(script.questions) - progress.question_index - 1
    each = NEW_QUESTION_MIN_SECONDS
    if progress.probes_used >= USUAL_PROBES:
        each = max(each, 0.75 * script.duration_seconds / len(script.questions))
    return PROBE_MIN_SECONDS + each * unasked
