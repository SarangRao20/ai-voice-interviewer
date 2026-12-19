import pytest
from pypdf.errors import PyPdfError

from app.interview import resume
from app.interview.evon import observation


def test_a_half_filled_finding_does_not_lose_the_reply():
    text = '{"intent":"repeat","findings":[{"point":1,"turn":2,"quote":"","result":""}]}'
    assert observation(text).findings == []


def test_a_resume_with_no_text_is_refused():
    with pytest.raises((PyPdfError, ValueError)):
        resume.extract_text(b"%PDF-1.7 not really a document")
