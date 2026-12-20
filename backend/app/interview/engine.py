"""Interview rules. Pure functions: no I/O, no model calls, so every rule is unit tested.

The agent proposes a move and natural spoken phrasing. These rules own the dialogue phase,
clock safety, fairness invariants (core question text stays intact unless explicitly reframed),
and caps on follow-ups, hints, reframings, and restarts.
"""

from dataclasses import replace

from app.interview.domain import Action, Decision, Progress, Proposal, Script
from app.interview.router_rules import clean_spoken_reply

# A safety cap. Follow-ups normally stop earlier: when everything is shown, or answers stop adding to it.
MAX_PROBES_PER_QUESTION = 2
# Past this many, a follow-up is only asked while the later questions keep most of their share of the time.
USUAL_PROBES = 1
MAX_DRY_ANSWERS = 2
MAX_REPEATS_PER_QUESTION = 1
MAX_TOTAL_REPEATS = 2
MAX_HINTS_PER_QUESTION = 1
MAX_REFRAMES_PER_QUESTION = 1
MAX_RESTARTS = 1
MAX_EMPTY_TOPICS = 2
# No probes in the final stretch: the remaining time goes to questions not yet asked.
PROBE_MIN_SECONDS = 30
# Starting a question that cannot be answered in time helps no one.
NEW_QUESTION_MIN_SECONDS = 45
EXPLORE_MIN_SECONDS = 90
MAX_EXPLORE_TOPICS = 3
EXPLORE_PROBES = 3
WRAP_UP_MIN_SECONDS = 60

INTRODUCTION = "Could you tell me a little about yourself?"
LETS_BEGIN = "Let's begin."
READY = "Can you hear me clearly?"
INTRODUCE = f"Great. {INTRODUCTION}"
RESTART_LINE = f"Of course, let's start fresh. {READY}"
# Said when the interview moves to another part: their work, their projects, then the role's own questions.
SECTION_LINES = {
    "experience": "Let's talk about your work experience.",
    "project": "Now, let's talk about your projects.",
    "": "Alright, now a few questions on the skills for this role.",
}

WRAP_UP = "Before we finish, is there anything you'd like to add or correct about your technical answers?"
CLOSING = "Thanks for walking me through your work today. The hiring team will review your answers. Take care."
TAKE_YOUR_TIME = "Sure, take your time."
WAIT_LINES = (
    TAKE_YOUR_TIME,
    "No rush. Go ahead whenever you're ready.",
    "Of course, take a moment.",
)
DEFAULT_UNSURE_PROBE = "That's okay. Which part of it do you know, even roughly?"
UNSURE_PROBES = (
    DEFAULT_UNSURE_PROBE,
    "No problem at all. How would you think about starting it?",
    "Fair enough. What's a rough first step you'd try?",
    "Totally fine. Does any small piece of it ring a bell?",
)
DEFAULT_MOVING_ON = "No problem, let's try a different one."
MOVING_ON_LINES = (
    DEFAULT_MOVING_ON,
    "Got it, let's move ahead.",
    "That's fine, let's keep moving.",
    "Alright, let's leave that one there.",
    "Fair enough, let's keep going.",
    "No worries, let's move on.",
)
INTRO_REPEAT_LINES = (
    "No worries, whenever you're ready, share a bit about your background.",
    "Whenever you're ready, tell me a little about what you've been working on.",
    "Take a moment, then share a brief overview of your experience.",
)
READY_REPEAT_LINES = (
    "Sure, can you hear me okay?",
    "Just checking, is my voice coming through clearly?",
)
REPEAT_OPENERS = (
    "Sure.",
    "Of course.",
    "No problem.",
    "Happy to repeat that.",
)
REPEAT_SKIP_LINES = (
    "You can also say skip if you'd prefer to move on.",
    "Feel free to take a guess, or say skip to go to the next one.",
    "Take a shot if you'd like, or just say skip to continue.",
)
# Said to someone who sounds nervous, before carrying on.
REASSURANCE = "No rush, you're doing fine."
# Varied but neutral: they acknowledge an answer without judging it, and the same line repeated three
# times is what makes an interviewer sound like a machine. Fixed per position, so audio can be prepared.
TRANSITIONS = ("", "Alright.", "")
LAST_TRANSITION = "Alright, last one."
LAST_ROLE_TRANSITION = "Last one from the role list."
ANOTHER_TOPIC = "Is there another project or skill you'd like to tell me about?"
ROLE_QUESTIONS_DONE = "That's it for the role questions. I'd like to hear about what you know best."


def opening(script: Script) -> Decision:
    minutes = round(script.duration_seconds / 60)
    first = script.questions[0].text
    name = script.candidate.split()[0] if script.candidate.split() else ""
    hello = (
        f"Hi{' ' + name if name else ''}, I'm Roundzero, your AI interviewer for the {script.role} role. "
        f"We have up to {minutes} minutes. If a question isn't clear, just ask and I'll repeat or explain it."
    )
    if script.warm_up:
        progress = Progress(introducing=True, awaiting_ready=True, last_asked=READY)
        return Decision(Action.WAIT, f"{hello} {READY}", progress)
    say = f"{hello} Here's the first one. {first}"
    return Decision(Action.NEXT_QUESTION, say, Progress(last_asked=first))


def scripted_lines(script: Script) -> list[str]:
    """Every fixed line after the opening, in the order a call can need them."""
    first = [script.questions[0].text] if script.warm_up else []
    later = [_next_question_line(script, index) for index in range(1, len(script.questions))]
    return first + later + ([WRAP_UP] if script.warm_up else []) + [CLOSING]


def _next_question_line(script: Script, index: int, text: str | None = None) -> str:
    question = script.questions[index]
    if question.section != script.questions[index - 1].section:
        lead = SECTION_LINES[question.section]
    elif index == len(script.questions) - 1:
        lead = LAST_ROLE_TRANSITION if script.warm_up else LAST_TRANSITION
    else:
        lead = TRANSITIONS[(index - 1) % len(TRANSITIONS)]
    return f"{lead} {text or question.text}".strip()


def _pick_unused(pool: tuple[str, ...], used: list[str]) -> str:
    """Pick the first stock line not yet used in this call, or fall back to the least-recent one."""
    seen = {line.casefold() for line in used}
    for line in pool:
        if line.casefold() not in seen:
            return line
    for line in pool:
        if not used or line.casefold() != used[-1].casefold():
            return line
    return pool[0]


def topic_fallback(progress: Progress, seen: set[str] | None = None) -> str:
    """Natural strengths opener when the model supplied none, skipping anything already asked."""
    asked = seen if seen is not None else {t.casefold().strip() for t in progress.explored_topics}
    candidates: list[str] = []
    if progress.strengths:
        for index, strength in enumerate(progress.strengths):
            if index == 0:
                candidates.append(
                    f"You mentioned {strength}. What's something you built with it, and what was your part?"
                )
            else:
                candidates.append(
                    f"You also mentioned {strength}. What's a concrete project or problem you tackled with it?"
                )
    if not progress.explored:
        candidates.append("Tell me about a project you're proud of. What was your part in it?")
    candidates.append(ANOTHER_TOPIC)
    for line in candidates:
        if line.casefold().strip() not in asked:
            return line
    return ""


def next_move(script: Script, progress: Progress, proposal: Proposal, elapsed_seconds: float) -> Decision:
    # Merge newly discovered candidate strengths and summary into call-wide memory.
    if proposal.strengths:
        known = {item.casefold() for item in progress.strengths}
        new = [item for item in proposal.strengths if item.casefold() not in known]
        if new:
            progress = replace(progress, strengths=[*progress.strengths, *new][:6])
    if proposal.candidate_summary and not progress.candidate_summary:
        progress = replace(progress, candidate_summary=proposal.candidate_summary[:300])
    if proposal.intent:
        progress = replace(progress, last_intents=[*progress.last_intents, proposal.intent][-5:])

    decision = _next_move(script, progress, proposal, elapsed_seconds)

    # Clean every outgoing spoken line so bare labels ("role assigned") never slip into TTS.
    lead, say = clean_spoken_reply(decision.lead, decision.say, decision.progress.last_said)
    if not say:
        say = decision.say.strip()
    spoken = f"{lead} {say}".strip()
    used_leads = decision.progress.used_leads
    if lead:
        used_leads = [*used_leads, lead][-5:]
    updated = replace(decision.progress, last_said=spoken, used_leads=used_leads)
    return replace(decision, lead=lead, say=say, progress=updated)


def _wait_line(progress: Progress, proposal: Proposal) -> str:
    candidate = proposal.say.strip()
    recent = {progress.last_said.casefold(), *(item.casefold() for item in progress.used_leads)}
    if candidate and "?" not in candidate and len(candidate.split()) <= 12 and candidate.casefold() not in recent:
        return candidate
    for line in WAIT_LINES:
        if line.casefold() != progress.last_said.casefold():
            return line
    return WAIT_LINES[1]


def _next_move(script: Script, progress: Progress, proposal: Proposal, elapsed_seconds: float) -> Decision:
    remaining = script.duration_seconds - elapsed_seconds

    if proposal.action is Action.RESTART and progress.restarts_used < MAX_RESTARTS and remaining > NEW_QUESTION_MIN_SECONDS:
        restarted = Progress(
            introducing=True,
            awaiting_ready=True,
            last_asked=READY,
            restarts_used=progress.restarts_used + 1,
            strengths=list(progress.strengths),
            candidate_summary=progress.candidate_summary,
            last_intents=list(progress.last_intents),
        )
        return Decision(Action.RESTART, RESTART_LINE, restarted)

    if progress.wrapping_up:
        if remaining > 0 and proposal.action is Action.REPEAT:
            return Decision(Action.REPEAT, WRAP_UP, progress)
        if remaining > 0 and proposal.action is Action.WAIT:
            return Decision(Action.WAIT, _wait_line(progress, proposal), progress)
        return Decision(Action.END, CLOSING, progress)

    if progress.introducing:
        return _after_introduction(script, progress, proposal, remaining)

    if progress.exploring:
        if proposal.assessed:
            progress = replace(
                progress,
                dry_answers=0 if proposal.gained else progress.dry_answers + 1,
                topic_gained=progress.topic_gained or proposal.gained,
            )
    elif proposal.assessed:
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
    needs_moving_on = action is Action.NEXT_QUESTION and (
        (not lead.strip() and proposal.bridge.strip() == DEFAULT_MOVING_ON)
        or (overridden and proposal.intent in ("help", "repeat") and not proposal.bridge.strip())
    )
    if needs_moving_on:
        picked = _pick_unused(MOVING_ON_LINES, progress.used_lines)
        proposal = proposal.model_copy(update={"bridge": picked})
        progress = replace(progress, used_lines=[*progress.used_lines, picked])

    match action:
        case Action.WAIT:
            return Decision(action, _wait_line(progress, proposal), progress, overridden)
        case Action.REFRAME:
            say = proposal.say.strip()
            qid = script.questions[progress.question_index].id
            outcomes = {**progress.question_outcomes, qid: "reframed"}
            progress = replace(
                progress,
                reframes_used=progress.reframes_used + 1,
                last_asked=say,
                question_outcomes=outcomes,
            )
            return Decision(action, say, progress, overridden, REASSURANCE if proposal.nervous else "")
        case Action.EXPLAIN:
            say = proposal.say.strip()
            progress = replace(progress, hints_used=progress.hints_used + 1, last_asked=say)
            return Decision(action, say, progress, overridden, REASSURANCE if proposal.nervous else "")
        case Action.PROBE:
            probe = proposal.probe.strip()
            if probe == DEFAULT_UNSURE_PROBE:
                probe = _pick_unused(UNSURE_PROBES, progress.used_lines)
                progress = replace(progress, used_lines=[*progress.used_lines, probe])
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
                skip_hint = _pick_unused(REPEAT_SKIP_LINES, progress.used_lines)
                progress = replace(progress, used_lines=[*progress.used_lines, skip_hint])
                say = f"{progress.last_asked} {skip_hint}"
            elif proposal.rephrase:
                progress = replace(progress, last_asked=proposal.rephrase)
                say = f"Let me put it another way. {proposal.rephrase}"
            elif proposal.clarify:
                say = "I missed that. Could you say it again?"
            elif progress.last_asked.startswith(("Sure.", "Of course.", "No problem.")):
                say = progress.last_asked
            else:
                opener = _pick_unused(REPEAT_OPENERS, progress.used_lines)
                progress = replace(progress, used_lines=[*progress.used_lines, opener])
                say = f"{opener} {progress.last_asked}"
            return Decision(action, say, progress, overridden)
        case Action.NEXT_QUESTION if progress.exploring:
            return _after_role_questions(script, progress, proposal, remaining, overridden)
        case Action.NEXT_QUESTION:
            index = progress.question_index + 1
            question = script.questions[index]
            asked_text = (
                progress.asked_as.get(question.id, question.text)
                if not question.section
                else question.text
            )
            progress = progress.next_question(index, asked_text)
            calm = REASSURANCE if proposal.nervous else ""
            if proposal.bridge and question.section == script.questions[index - 1].section:
                return Decision(action, asked_text, progress, overridden, f"{calm} {proposal.bridge}".strip())
            return Decision(action, _next_question_line(script, index, asked_text), progress, overridden, calm or proposal.bridge)
        case Action.END:
            if (
                script.warm_up
                and proposal.action is not Action.END
                and (proposal.assessed or bool(progress.strengths or proposal.topic.strip()))
                and progress.question_index == len(script.questions) - 1
            ):
                return _after_role_questions(script, progress, proposal, remaining, overridden)
            return Decision(action, CLOSING, progress, overridden)
    return Decision(Action.END, CLOSING, progress, overridden)


def _after_role_questions(
    script: Script, progress: Progress, proposal: Proposal, remaining: float, overridden: bool
) -> Decision:
    """Use remaining time for an unscored conversation about the candidate's own work before wrapping up.

    Remembers every topic already asked so the model can never repeat one, and stops after two
    consecutive empty/declined topics rather than dragging the candidate through a third.
    """
    if progress.exploring:
        empty_topics = 0 if progress.topic_gained else progress.empty_topics + 1
        progress = replace(progress, empty_topics=empty_topics)

    if (
        script.warm_up
        and remaining >= EXPLORE_MIN_SECONDS
        and progress.explored < MAX_EXPLORE_TOPICS
        and progress.empty_topics < MAX_EMPTY_TOPICS
    ):
        seen = {t.casefold().strip() for t in progress.explored_topics}
        proposed = proposal.topic.strip()
        if proposed and proposed.casefold() not in seen:
            opener = proposed
        else:
            opener = topic_fallback(progress, seen)
        if opener and opener.casefold().strip() not in seen:
            lead = proposal.bridge if progress.exploring else f"{proposal.bridge} {ROLE_QUESTIONS_DONE}".strip()
            explore = replace(
                progress.next_question(progress.question_index, opener),
                exploring=True,
                explored=progress.explored + 1,
                explored_topics=[*progress.explored_topics, opener],
                topic_gained=False,
            )
            return Decision(Action.NEXT_QUESTION, opener, explore, overridden, lead)
    if script.warm_up and remaining >= WRAP_UP_MIN_SECONDS:
        wrap_lead = proposal.bridge if "question" not in proposal.bridge.casefold() else "Alright, let's wrap things up."
        wrap = replace(
            progress.next_question(progress.question_index, WRAP_UP),
            exploring=False,
            wrapping_up=True,
        )
        return Decision(Action.NEXT_QUESTION, WRAP_UP, wrap, overridden, wrap_lead)
    return Decision(Action.END, CLOSING, progress, overridden, proposal.bridge)


def _after_introduction(script: Script, progress: Progress, proposal: Proposal, remaining: float) -> Decision:
    """Before the first question nothing is scored or probed: confirm hearing, then intro."""
    if proposal.action is Action.END or remaining <= 0:
        return Decision(Action.END, CLOSING, progress)
    if proposal.action is Action.WAIT:
        return Decision(Action.WAIT, _wait_line(progress, proposal), progress)
    if proposal.action is Action.REPEAT:
        pool = READY_REPEAT_LINES if progress.awaiting_ready else INTRO_REPEAT_LINES
        line = _pick_unused(pool, progress.used_lines)
        progress = replace(
            progress,
            repeats_used=progress.repeats_used + 1,
            used_lines=[*progress.used_lines, line],
        )
        return Decision(Action.REPEAT, line, progress)
    if remaining < NEW_QUESTION_MIN_SECONDS:
        return Decision(Action.END, CLOSING, progress)
    core = sum(not q.section for q in script.questions)
    if progress.awaiting_ready and remaining >= NEW_QUESTION_MIN_SECONDS * (core + 1):
        if script.resume_topic and remaining >= 90 * core + 90:
            question = f"To start, what was your part in {script.resume_topic}?"
            return Decision(
                Action.WAIT,
                question,
                replace(progress, awaiting_ready=False, repeats_used=0, last_asked=question),
            )
        return Decision(
            Action.WAIT,
            INTRODUCE,
            replace(progress, awaiting_ready=False, repeats_used=0, last_asked=INTRODUCTION),
        )
    first = script.questions[0]
    warmth = REASSURANCE if proposal.nervous else proposal.bridge or proposal.ack or "Thanks."
    opener = SECTION_LINES[first.section] if first.section else LETS_BEGIN
    if script.resume_topic:
        opener = "Let's move to the role questions."
    return Decision(
        Action.NEXT_QUESTION,
        first.text,
        replace(progress.next_question(0, first.text), introducing=False, awaiting_ready=False),
        lead=f"{warmth} {opener}",
    )


def _allowed_action(script: Script, progress: Progress, proposal: Proposal, remaining: float) -> Action:
    action = proposal.action
    if remaining <= 0:
        return Action.END
    if action is Action.REFRAME and (
        not proposal.say.strip()
        or progress.reframes_used >= MAX_REFRAMES_PER_QUESTION
        or remaining < PROBE_MIN_SECONDS
    ):
        action = Action.EXPLAIN if (proposal.say.strip() and progress.hints_used < MAX_HINTS_PER_QUESTION) else Action.NEXT_QUESTION
    if action is Action.EXPLAIN and (
        not proposal.say.strip()
        or progress.hints_used >= MAX_HINTS_PER_QUESTION
        or remaining < PROBE_MIN_SECONDS
    ):
        action = Action.NEXT_QUESTION
    # A second help request after the hint was already given should move on kindly, not re-read the hint.
    if action is Action.REPEAT and proposal.intent == "help" and progress.hints_used >= MAX_HINTS_PER_QUESTION:
        action = Action.NEXT_QUESTION
    # After two repeats on the same question (three total prompts), stop looping and move on.
    if action is Action.REPEAT and progress.repeats_used >= MAX_TOTAL_REPEATS:
        action = Action.NEXT_QUESTION
    if progress.exploring:
        if action is Action.PROBE and (
            not proposal.probe.strip()
            or progress.probes_used >= EXPLORE_PROBES
            or progress.dry_answers >= MAX_DRY_ANSWERS
            or remaining < WRAP_UP_MIN_SECONDS + PROBE_MIN_SECONDS
        ):
            action = Action.NEXT_QUESTION
        return action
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
