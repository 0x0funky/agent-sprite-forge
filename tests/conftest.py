"""Suite-wide isolation for pytest: grok children (forge_doctor.isolated_env) get their empty home folder under the
session's temporary folder, never the real %LOCALAPPDATA%/agent-sprite-forge/grok-home. A test that checks the
default location deletes FORGE_GROK_ISOLATED_HOME itself. The Antigravity route looks for images in an empty agy
home under the same temporary folder, never the real ~/.gemini, and no test inherits a configured agent model."""
from __future__ import annotations

import pytest


@pytest.fixture(scope="session")
def _grok_home_root(tmp_path_factory):
    return tmp_path_factory.mktemp("isolated-grok-home")


@pytest.fixture(scope="session")
def _agy_home_root(tmp_path_factory):
    return tmp_path_factory.mktemp("isolated-agy-home")


@pytest.fixture(autouse=True)
def _isolated_cli_homes(_grok_home_root, _agy_home_root, monkeypatch):
    monkeypatch.setenv("FORGE_GROK_ISOLATED_HOME", str(_grok_home_root))
    monkeypatch.setenv("FORGE_AGY_HOME", str(_agy_home_root))
    monkeypatch.delenv("FORGE_AGY_MODEL", raising=False)
