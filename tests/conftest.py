import pytest

from pipeline.bible import Bible


@pytest.fixture(scope="session")
def bible():
    return Bible()
