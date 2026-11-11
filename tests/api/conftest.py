import pytest

from tests.support.client import ApiClient


@pytest.fixture
def seeded(base_url):
    """Factory: seeded(Scenario) -> ApiClient bound to a fresh session."""
    def _seed(sc) -> ApiClient:
        return ApiClient(base_url).seed(sc.to_json())
    return _seed
