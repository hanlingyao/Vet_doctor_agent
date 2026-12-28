import pytest

from tests.fakes import CASE_SUMMARY, VALID_TRIAGE


@pytest.fixture
def valid_triage():
    return dict(VALID_TRIAGE)


@pytest.fixture
def case_summary():
    return dict(CASE_SUMMARY)
