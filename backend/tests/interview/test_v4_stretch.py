from app.interview.domain import Action, Progress, Proposal
from app.interview.engine import next_move


def test_optional_stretch_does_not_erase_baseline(script):
    p = Proposal(action=Action.PROBE, probe='What happens during a network partition?', assessed=True, points=1, stretch=True, findings=[{'point':1,'result':'supported'}])
    d = next_move(script, Progress(), p, 30)
    assert d.action == Action.PROBE and d.progress.stretched
    failed = Proposal(action=Action.PROBE, probe='Another question?', assessed=True, points=1, findings=[{'point':1,'result':'incorrect'}])
    d2 = next_move(script, d.progress, failed, 60)
    assert d2.action == Action.NEXT_QUESTION
