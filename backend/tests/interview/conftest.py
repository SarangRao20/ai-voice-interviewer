import pytest

from app.interview.domain import Question, Script


@pytest.fixture
def script() -> Script:
    return Script(
        role="Backend Engineer",
        duration_seconds=15 * 60,
        warm_up=False,
        questions=(
            Question(
                "authz", "How did your service decide what a user may do?", "Identity vs current permission."
            ),
            Question(
                "cache", "What would you cache, and how would it go stale?", "A concrete invalidation path."
            ),
        ),
    )
