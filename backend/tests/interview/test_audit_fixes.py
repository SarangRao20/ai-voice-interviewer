from app.interview.assessment import _checked_intent, _rephrases, expectation_points, substantial
from app.interview.reading import Finding, rejection


def test_short_technical_evidence():
    for answer in ('O(1)', 'PostgreSQL', 'HTTP 401', 'C'):
        assert substantial(answer)
        assert rejection(Finding(question='q', point=1, quote=answer, result='supported', reason='Correct'), [{'id':'q','expectation':'Correct answer'}], [{'speaker':'candidate','question':'q','text':answer}]) is None
    assert not substantial('the')
    assert not substantial('')


def test_clarification_and_duplicate():
    assert _checked_intent('clarify', 'I do not know which project you mean.') == 'clarify'
    assert _rephrases('What is JWT?', 'What is JWT?')
    assert not _rephrases('What is JWT?', 'What is SQL?')
    assert expectation_points('One\n\n Two ') == ['One','Two']
