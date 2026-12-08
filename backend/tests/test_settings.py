"""Settings from environment variables and production fail-fast (ADR-002)."""

import pytest

from app.main import create_app
from app.settings import SECRET_NAMES, Settings, SettingsError
from tests.helpers import UNREACHABLE_DATABASE_URL, make_settings

STRONG = "k3Jf9xQ2mZ7vR1tY8wE4uI6oP0aS5dFg"  # 32 random-looking bytes


def prod_env(**overrides: str) -> dict[str, str]:
    env = {
        "APP_ENV": "production",
        "DATABASE_URL": UNREACHABLE_DATABASE_URL,
        "APP_ORIGIN": "https://example.com",
    }
    env.update({name: STRONG + name for name in SECRET_NAMES})
    env.update(overrides)
    return env


def test_settings_prod_valid():
    settings = Settings.from_env(prod_env())
    assert settings.app_env == "production"
    assert not settings.is_development


@pytest.mark.parametrize("name", SECRET_NAMES)
@pytest.mark.parametrize(
    "bad_value",
    ["", "change-me", "change-me-to-a-long-random-value-0123456789", "secret", "too-short"],
)
def test_settings_fail_fast_prod(name, bad_value):
    with pytest.raises(SettingsError) as exc:
        Settings.from_env(prod_env(**{name: bad_value}))
    assert name in str(exc.value)
    if bad_value:
        assert bad_value not in str(exc.value)  # never print the secret


def test_settings_fail_fast_prod_missing_secret():
    env = prod_env()
    del env["SERVER_JWT_SECRET"]
    with pytest.raises(SettingsError):
        Settings.from_env(env)


def test_settings_default_env_is_production():
    env = prod_env()
    del env["APP_ENV"]
    with pytest.raises(SettingsError):
        Settings.from_env({**env, "SERVER_JWT_SECRET": ""})


def test_settings_dev_allows_simple_secrets():
    settings = Settings.from_env(
        {
            "APP_ENV": "development",
            "DATABASE_URL": UNREACHABLE_DATABASE_URL,
            "APP_ORIGIN": "https://localhost",
        }
    )
    assert settings.is_development


def test_settings_requires_database_url():
    with pytest.raises(SettingsError):
        Settings.from_env({"APP_ENV": "development"})


def test_settings_rejects_unknown_env():
    with pytest.raises(SettingsError):
        Settings.from_env({"APP_ENV": "staging", "DATABASE_URL": UNREACHABLE_DATABASE_URL})


def test_create_app_fails_fast_in_prod(monkeypatch):
    for key, value in prod_env(SERVER_RESET_SECRET="").items():
        monkeypatch.setenv(key, value)
    with pytest.raises(SettingsError):
        create_app()


@pytest.mark.anyio
async def test_docs_only_in_development(client_for):
    dev = client_for(create_app(make_settings(app_env="development")))
    assert (await dev.get("/api/docs")).status_code == 200
    assert (await dev.get("/api/openapi.json")).status_code == 200

    prod = client_for(create_app(Settings.from_env(prod_env())))
    assert (await prod.get("/api/docs")).status_code == 404
    assert (await prod.get("/api/openapi.json")).status_code == 404
    assert (await prod.get("/docs")).status_code == 404


@pytest.mark.parametrize("origin", ["", "localhost", "ftp://x"])
def test_settings_requires_app_origin(origin):
    with pytest.raises(SettingsError):
        Settings.from_env(prod_env(APP_ORIGIN=origin))


def test_settings_app_origin_trailing_slash_removed():
    assert (
        Settings.from_env(prod_env(APP_ORIGIN="https://example.com/")).app_origin
        == "https://example.com"
    )
