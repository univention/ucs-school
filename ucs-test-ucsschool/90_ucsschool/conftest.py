import pytest

from univention.testing import ucr as ucr_test

pytest_plugins = ["univention.testing.conftest", "univention.testing.ucsschool.conftest"]


@pytest.fixture(scope="session")
def ucr():
    with ucr_test.UCSTestConfigRegistry() as ucr:
        yield ucr
