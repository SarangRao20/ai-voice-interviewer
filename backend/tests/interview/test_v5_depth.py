from app.interview.assessment import Observation, interpret
from app.interview.domain import Action, Turn


def test_depth_survives_interpretation(script):
    text = "We check the current permission in the database"
    observation = Observation(intent="answer", findings=[{"point": 1, "turn": 1, "quote": text, "result": "supported", "reason": "Checks permission"}], basis="current permission", probe="What happens if the database is unavailable?", stretch=True, depth="edge_case")
    proposal = interpret(observation, script.questions[0], [Turn("candidate", text)])
    assert proposal.action == Action.PROBE
    assert proposal.depth == "edge_case"
    assert proposal.stretch
