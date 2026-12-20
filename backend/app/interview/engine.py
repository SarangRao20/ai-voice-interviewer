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
READY = "Can you hear me clearly?"
INTRODUCE = f"Take your time. {INTRODUCTION}"
# Said when the interview moves to another part: their work, their projects, then the role's own questions.
SECTION_LINES = {
    "experience": "Let's talk about your work experience.",
    "project": "Now, let's talk about your projects.",
    "": "Alright, now a few questions on the skills for this role.",
}

WRAP_UP = "Before we finish, is there anything you'd like to add or correct about your technical answers?"
CLOSING = "Thanks for walking me through your work today. The hiring team will review your answers. Take care."
TAKE_YOUR_TIME = "Sure, take your time."
# Said to someone who sounds nervous, before carrying on.
REASSURANCE = "No rush, you're doing fine."
# Varied but neutral: they acknowledge an answer without judging it, and the same line repeated three
# times is what makes an interviewer sound like a machine. Fixed per position, so audio can be prepared.
TRANSITIONS = ("", "Alright.", "")
LAST_TRANSITION = "Alright, last one."


def opening(script: Script) -> Decision:
    minutes = round(script.duration_seconds / 60)
    first = script.questions[0].text
    name = script.candidate.split()[0] if script.candidate.split() else ""
    hello = (
        f"Hi{' ' + name if name else ''}, I'm your AI interviewer for the {script.role} role. "
        f"We have up to {minutes} minutes. Feel free to pause or ask me to repeat a question."
    )
    if script.warm_up:
        progress = Progress(introducing=True, awaiting_ready=True, last_asked=READY)
        return Decision(Action.WAIT, f"{hello} {READY}", progress)
    say = f"{hello} Here's the first one. {first}"
    return Decision(Action.NEXT_QUESTION, say, Progress(last_asked=first))


def scripted_lines(script: Script) -> list[str]:
    """Every fixed line after the opening, in the order a call can need them."""
    first = [script.questions[0].text] if script.warm_up else []
    return first + [_next_question_line(script, index) for index in range(1, len(script.questions))] + ([WRAP_UP] if script.warm_up else []) + [CLOSING]


def _next_question_line(script: Script, index: int) -> str:
    question = script.questions[index]
    if question.section != script.questions[index - 1].section:
        lead = SECTION_LINES[question.section]
    elif index == len(script.questions) - 1:
        lead = LAST_TRANSITION
    else:
        lead = TRANSITIONS[(index - 1) % len(TRANSITIONS)]
    return f"{lead} {question.text}".strip()


def next_move(script: Script, progress: Progress, proposal: Proposal, elapsed_seconds: float) -> Decision:
    remaining = script.duration_seconds - elapsed_seconds
    if progress.wrapping_up:
        if remaining > 0 and proposal.action is Action.REPEAT:
            return Decision(Action.REPEAT, WRAP_UP, progress)
        if remaining > 0 and proposal.action is Action.WAIT:
            return Decision(Action.WAIT, TAKE_YOUR_TIME, progress)
        return Decision(Action.END, CLOSING, progress)
    if progress.introducing:
        return _after_introduction(script, progress, proposal, remaining)
    if proposal.assessed:
        updates = {str(f["point"]): f["result"] for f in proposal.findings}
        if progress.stretched:
            updates = {p: r for p, r in updates.items() if progress.shown.get(p) != "supported" or r == "supported"}
        progress = replace(
            progress,
            dry_answers=0 if proposal.gained else progress.dry_answers + 1,
            shown=progress.shown | updates,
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
            exhausted = progress.repeats_used >= MAX_REPEATS_PER_QUESTION
            progress = replace(progress, repeats_used=progress.repeats_used + 1)
            if exhausted and not proposal.rephrase:
                say = f"{progress.last_asked} You can also say skip if you prefer."
            elif proposal.rephrase:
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
            # The line already says where the interview goes next: a remark before it would double up.
            calm = REASSURANCE if proposal.nervous else ""
            return Decision(action, _next_question_line(script, index), progress, overridden, calm)
        case Action.END:
            if (
                script.warm_up and proposal.action is not Action.END and proposal.assessed
                and progress.question_index == len(script.questions) - 1 and remaining >= 60
            ):
                wrap = Progress(question_index=progress.question_index, wrapping_up=True, last_asked=WRAP_UP)
                return Decision(Action.NEXT_QUESTION, WRAP_UP, wrap, overridden)
            return Decision(action, CLOSING, progress, overridden)


def _after_introduction(script: Script, progress: Progress, proposal: Proposal, remaining: float) -> Decision:
    """Nothing before the first question is scored or probed: first they say they are ready, then they
    introduce themselves."""
    if proposal.action is Action.END or remaining <= 0:
        return Decision(Action.END, CLOSING, progress)
    if proposal.action is Action.WAIT:
        return Decision(Action.WAIT, TAKE_YOUR_TIME, progress)
    if proposal.action is Action.REPEAT:
        progress = replace(progress, repeats_used=progress.repeats_used + 1)
        return Decision(Action.REPEAT, f"Sure. {progress.last_asked}", progress)
    if remaining < NEW_QUESTION_MIN_SECONDS:
        return Decision(Action.END, CLOSING, progress)
    core = sum(not q.section for q in script.questions)
    if progress.awaiting_ready and remaining >= NEW_QUESTION_MIN_SECONDS * (core + 1):
        if script.resume_topic and remaining >= 90 * core + 90:
            question = f"To start, what was your part in {script.resume_topic}?"
            return Decision(Action.WAIT, question, Progress(introducing=True, last_asked=question))
        return Decision(Action.WAIT, INTRODUCE, Progress(introducing=True, last_asked=INTRODUCTION))
    first = script.questions[0]
    warmth = REASSURANCE if proposal.nervous else proposal.ack or "Thanks."
    opener = SECTION_LINES[first.section] if first.section else LETS_BEGIN
    if script.resume_topic:
        opener = "Let's move to the role questions."
    return Decision(
        Action.NEXT_QUESTION, first.text, Progress(last_asked=first.text), lead=f"{warmth} {opener}"
    )


def _allowed_action(script: Script, progress: Progress, proposal: Proposal, remaining: float) -> Action:
    action = proposal.action
    if remaining <= 0:
        return Action.END
    if action is Action.PROBE and (
        not proposal.probe.strip()
        # At most one optional stretch after baseline evidence is complete.
        or (_all_shown(progress, proposal) and (not proposal.stretch or progress.stretched))
        # Two answers in a row added nothing: that is their limit, and pressing on would only be grilling.
        or progress.dry_answers >= MAX_DRY_ANSWERS
        or not can_probe(script, progress, remaining, stretch=proposal.stretch)
    ):
        action = Action.NEXT_QUESTION
    # Clarification is not an answer. Keep the current question until the clock expires
    # or the candidate explicitly skips it.
    if action is Action.NEXT_QUESTION and (
        progress.question_index + 1 >= len(script.questions) or remaining < NEW_QUESTION_MIN_SECONDS
    ):
        action = Action.END
    return action


def _all_shown(progress: Progress, proposal: Proposal) -> bool:
    return 0 < proposal.points == len(progress.shown) and set(progress.shown.values()) == {"supported"}


def supplemental_slots(seconds: int, core: int) -> int:
    """Allow a minute to open, 90 seconds per core question and a minute per resume topic."""
    spare = seconds - 60 - 90 * core
    return min(2 if seconds >= 1200 else 1, max(0, spare // 60))


def can_probe(script: Script, progress: Progress, remaining: float, *, stretch: bool = False) -> bool:
    """Estimate the time still needed, independent of whether a candidate uploaded a resume."""
    if progress.probes_used >= MAX_PROBES_PER_QUESTION or progress.stretched:
        return False
    later = script.questions[progress.question_index + 1:]
    supplemental = bool(script.questions[progress.question_index].section)
    unasked = len(later) if supplemental else sum(not q.section for q in later)
    each = max(NEW_QUESTION_MIN_SECONDS, min(120, script.answer_seconds))
    reserve = 0
    if not supplemental and (stretch or progress.probes_used >= USUAL_PROBES):
        core = sum(not q.section for q in script.questions)
        each = max(each, 0.75 * script.duration_seconds / core)
        # Leave room for a closing discussion before spending time on optional depth.
        reserve = 60 * supplemental_slots(script.duration_seconds, core)
    return remaining >= PROBE_MIN_SECONDS + each * unasked + reserve
