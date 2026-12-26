"""Shared fixtures: a fake GitHub contents API and a helper to run the CLI."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any, Callable

import pytest

from gitops_replacer import __main__ as cli

API = "https://api.github.com"


class FakeResponse:
    def __init__(self, status_code: int, payload: Any = None) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> Any:
        if self._payload is None:
            raise ValueError("no JSON body")
        return self._payload


class FakeGitHub:
    """In-memory stand-in for requests.Session talking to the contents API."""

    def __init__(self) -> None:
        self.files: dict[tuple[str, str, str], str] = {}
        self.get_status: dict[str, int] = {}
        self.put_status = 200
        self.gets: list[str] = []
        self.puts: list[dict[str, Any]] = []

    def add_file(self, repository: str, branch: str, path: str, content: str) -> None:
        self.files[(repository, branch, path)] = content

    def get(self, url: str, **kwargs: Any) -> FakeResponse:
        self.gets.append(url)
        location, _, query = url.partition("?ref=")
        repository, _, path = location.removeprefix(f"{API}/repos/").partition("/contents/")
        if repository in self.get_status:
            return FakeResponse(self.get_status[repository], {"message": "failed"})
        content = self.files.get((repository, query, path))
        if content is None:
            return FakeResponse(404, {"message": "Not Found"})
        encoded = base64.b64encode(content.encode("utf-8")).decode()
        return FakeResponse(200, {"content": encoded, "sha": f"sha-{path}"})

    def put(self, url: str, **kwargs: Any) -> FakeResponse:
        body = json.loads(kwargs["data"])
        body["url"] = url
        body["decoded"] = base64.b64decode(body["content"]).decode("utf-8")
        self.puts.append(body)
        if self.put_status not in (200, 201):
            return FakeResponse(self.put_status)
        return FakeResponse(self.put_status, {"commit": {"sha": "abc123"}})


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    fake = FakeGitHub()
    monkeypatch.setattr(cli, "make_session", lambda: fake)
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    monkeypatch.delenv("GITHUB_REF", raising=False)
    monkeypatch.delenv("GIT_REF", raising=False)
    monkeypatch.delenv("GITHUB_API_URL", raising=False)
    return fake


@pytest.fixture
def write_config(tmp_path: Path) -> Callable[..., str]:
    def _write(entries: list[dict[str, str]], name: str = "gitops-replacer.json") -> str:
        path = tmp_path / name
        path.write_text(json.dumps({"gitops-replacer": entries}))
        return str(path)

    return _write


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> Callable[..., int]:
    """Run the CLI with the given arguments and return its exit code."""

    def _run(*argv: str) -> int:
        monkeypatch.setattr("sys.argv", ["gitops-replacer", *argv])
        with pytest.raises(SystemExit) as excinfo:
            cli.main()
        code = excinfo.value.code
        assert isinstance(code, int)
        return code

    return _run
