"""Tests for the marker based replacement."""

from __future__ import annotations

import pytest

from gitops_replacer.__main__ import replace_marked_value


def test_replaces_value_after_marker() -> None:
    content = "image:\n  # gitops-replacer: my-app\n  tag: 1.0.0\n"

    new_content, old_value, changed = replace_marked_value(content, "my-app", "1.1.0")

    assert new_content == "image:\n  # gitops-replacer: my-app\n  tag: 1.1.0\n"
    assert old_value == "1.0.0"
    assert changed is True


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ('  tag: "1.0.0"', '  tag: "2.0.0"'),
        ("  tag: '1.0.0'", "  tag: '2.0.0'"),
        ("  tag: 1.0.0  # pinned", "  tag: 2.0.0  # pinned"),
        ('  tag: "1.0.0" # pinned', '  tag: "2.0.0" # pinned'),
        ("  - version: 1.0.0", "  - version: 2.0.0"),
        ("targetRevision: 1.0.0", "targetRevision: 2.0.0"),
        ("  my-key:   1.0.0", "  my-key:   2.0.0"),
    ],
)
def test_preserves_formatting(line: str, expected: str) -> None:
    content = f"# gitops-replacer: dep\n{line}\nother: 1.0.0"

    new_content, old_value, changed = replace_marked_value(content, "dep", "2.0.0")

    assert new_content == f"# gitops-replacer: dep\n{expected}\nother: 1.0.0"
    assert old_value == "1.0.0"
    assert changed is True


def test_unchanged_when_value_is_current() -> None:
    content = "# gitops-replacer: dep\ntag: 1.0.0\n"

    new_content, old_value, changed = replace_marked_value(content, "dep", "1.0.0")

    assert new_content == content
    assert old_value == "1.0.0"
    assert changed is False


def test_missing_marker_reports_no_value() -> None:
    content = "tag: 1.0.0\n"

    new_content, old_value, changed = replace_marked_value(content, "dep", "2.0.0")

    assert new_content == content
    assert old_value is None
    assert changed is False


def test_only_matching_marker_is_replaced() -> None:
    content = "# gitops-replacer: frontend\ntag: 1.0.0\n# gitops-replacer: backend\ntag: 1.0.0\n"

    new_content, _, changed = replace_marked_value(content, "backend", "2.0.0")

    assert new_content == (
        "# gitops-replacer: frontend\ntag: 1.0.0\n# gitops-replacer: backend\ntag: 2.0.0\n"
    )
    assert changed is True


def test_marker_name_must_match_exactly() -> None:
    content = "# gitops-replacer: my-app-canary\ntag: 1.0.0\n"

    new_content, old_value, changed = replace_marked_value(content, "my-app", "2.0.0")

    assert new_content == content
    assert old_value is None
    assert changed is False


def test_every_occurrence_of_a_marker_is_replaced() -> None:
    content = "# gitops-replacer: dep\na: 1.0.0\n---\n# gitops-replacer: dep\nb: 1.0.0\n"

    new_content, _, changed = replace_marked_value(content, "dep", "2.0.0")

    assert (
        new_content == "# gitops-replacer: dep\na: 2.0.0\n---\n# gitops-replacer: dep\nb: 2.0.0\n"
    )
    assert changed is True


def test_marker_applies_to_next_line_only() -> None:
    content = "# gitops-replacer: dep\n\ntag: 1.0.0\n"

    new_content, old_value, changed = replace_marked_value(content, "dep", "2.0.0")

    assert new_content == content
    assert old_value is None
    assert changed is False


def test_marker_without_space_after_hash() -> None:
    content = "#gitops-replacer:dep\ntag: 1.0.0"

    new_content, _, changed = replace_marked_value(content, "dep", "2.0.0")

    assert new_content == "#gitops-replacer:dep\ntag: 2.0.0"
    assert changed is True


def test_value_containing_registry_and_digest() -> None:
    content = "# gitops-replacer: image\nimage: ghcr.io/org/app:1.0.0\n"
    new_value = "ghcr.io/org/app:1.1.0@sha256:" + "a" * 64

    new_content, old_value, changed = replace_marked_value(content, "image", new_value)

    assert new_content == f"# gitops-replacer: image\nimage: {new_value}\n"
    assert old_value == "ghcr.io/org/app:1.0.0"
    assert changed is True
