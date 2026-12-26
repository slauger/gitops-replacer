"""Tests for package metadata and the HTTP session."""

from __future__ import annotations

from importlib.metadata import version

from requests.adapters import HTTPAdapter

import gitops_replacer
from gitops_replacer.__main__ import make_session


def test_version_matches_package_metadata() -> None:
    assert gitops_replacer.__version__ == version("gitops-replacer")


def test_session_retries_on_server_errors() -> None:
    session = make_session()

    adapter = session.get_adapter("https://api.github.com")
    assert isinstance(adapter, HTTPAdapter)
    retries = adapter.max_retries

    assert retries.total == 5
    assert 503 in retries.status_forcelist
    assert retries.allowed_methods is not None
    assert "PUT" in retries.allowed_methods
