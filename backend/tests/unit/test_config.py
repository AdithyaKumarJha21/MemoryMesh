import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_configuration() -> None:
    settings = Settings()
    assert settings.api_prefix == "/api/v1"
    assert settings.frontend_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_environment_style_overrides() -> None:
    settings = Settings(app_name="Test Mesh", frontend_origins="http://localhost:3000, http://localhost:5173/")
    assert settings.app_name == "Test Mesh"
    assert settings.frontend_origins == ["http://localhost:3000", "http://localhost:5173"]


def test_invalid_api_prefix_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(api_prefix="api/v1")
