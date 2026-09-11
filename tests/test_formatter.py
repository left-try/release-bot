"""Unit tests for bot.formatter module (Task 1 TDD - Phase 03-01)."""
import pytest
from bot.formatter import (
    ArtifactLink,
    ReleasePayload,
    DEFAULT_TEMPLATE,
    escape_html,
    format_release,
)


# ---------------------------------------------------------------------------
# DEFAULT_TEMPLATE structure
# ---------------------------------------------------------------------------

def test_default_template_contains_placeholders():
    """DEFAULT_TEMPLATE must contain named placeholders for project, version, notes, artifact_links."""
    assert "{project}" in DEFAULT_TEMPLATE
    assert "{version}" in DEFAULT_TEMPLATE
    assert "{notes}" in DEFAULT_TEMPLATE
    assert "{artifact_links}" in DEFAULT_TEMPLATE


# ---------------------------------------------------------------------------
# escape_html
# ---------------------------------------------------------------------------

def test_escape_html_less_than():
    """escape_html converts < to &lt;."""
    assert escape_html("<") == "&lt;"


def test_escape_html_greater_than():
    """escape_html converts > to &gt;."""
    assert escape_html(">") == "&gt;"


def test_escape_html_ampersand():
    """escape_html converts & to &amp;."""
    assert escape_html("&") == "&amp;"


def test_escape_html_empty_string():
    """escape_html returns empty string for empty input."""
    assert escape_html("") == ""


def test_escape_html_plain_text_unchanged():
    """escape_html leaves plain text unchanged."""
    assert escape_html("hello world") == "hello world"


def test_escape_html_no_quote_escaping():
    """escape_html does not escape double quotes (quote=False)."""
    result = escape_html('"quoted"')
    assert '"' in result
    assert "&quot;" not in result


# ---------------------------------------------------------------------------
# format_release — basic output
# ---------------------------------------------------------------------------

def test_format_release_no_artifacts_contains_name_and_version():
    """format_release with no artifacts produces output containing project name and version."""
    payload = ReleasePayload(project="My App", version="1.0", message="Fixed bugs")
    result = format_release(payload)
    assert "My App" in result
    assert "v1.0" in result


def test_format_release_no_artifacts_contains_message():
    """format_release with no artifacts includes the message/notes text."""
    payload = ReleasePayload(project="My App", version="1.0", message="Fixed bugs")
    result = format_release(payload)
    assert "Fixed bugs" in result


def test_format_release_no_artifacts_no_trailing_blank_lines():
    """format_release with no artifacts has no trailing blank lines (result is stripped)."""
    payload = ReleasePayload(project="My App", version="1.0", message="Fixed bugs")
    result = format_release(payload)
    assert not result.endswith("\n")
    assert not result.endswith(" ")


def test_format_release_no_trailing_artifact_links_section_when_empty():
    """format_release with artifacts=[] does not contain '<a href' in output."""
    payload = ReleasePayload(project="My App", version="1.0", message="hi", artifacts=[])
    result = format_release(payload)
    assert "<a href" not in result


# ---------------------------------------------------------------------------
# format_release — artifact link rendering
# ---------------------------------------------------------------------------

def test_format_release_one_artifact_renders_anchor():
    """format_release with one artifact renders an HTML anchor tag."""
    payload = ReleasePayload(
        project="myapp",
        version="2.0",
        message="Release",
        artifacts=[ArtifactLink(name="Linux binary", url="https://example.com/app.tar.gz")],
    )
    result = format_release(payload)
    assert '<a href="https://example.com/app.tar.gz">Linux binary</a>' in result


def test_format_release_multiple_artifacts_renders_all():
    """format_release with multiple artifacts renders all anchor tags."""
    payload = ReleasePayload(
        project="myapp",
        version="3.0",
        message="Multi",
        artifacts=[
            ArtifactLink(name="Linux", url="https://example.com/linux"),
            ArtifactLink(name="macOS", url="https://example.com/mac"),
        ],
    )
    result = format_release(payload)
    assert '<a href="https://example.com/linux">Linux</a>' in result
    assert '<a href="https://example.com/mac">macOS</a>' in result


# ---------------------------------------------------------------------------
# format_release — HTML escaping of user-supplied content
# ---------------------------------------------------------------------------

def test_format_release_escapes_project_html():
    """format_release escapes HTML special chars in project name."""
    payload = ReleasePayload(
        project="<b>evil</b>",
        version="1.0",
        message="x",
    )
    result = format_release(payload)
    assert "<b>" not in result
    assert "&lt;b&gt;evil&lt;/b&gt;" in result


def test_format_release_escapes_artifact_name():
    """format_release escapes HTML special chars in artifact name."""
    payload = ReleasePayload(
        project="app",
        version="1.0",
        message="notes",
        artifacts=[ArtifactLink(name="Click <here>", url="https://example.com/file")],
    )
    result = format_release(payload)
    assert "Click <here>" not in result
    assert "Click &lt;here&gt;" in result


def test_format_release_escapes_artifact_url():
    """format_release escapes & in artifact URL (href attribute)."""
    payload = ReleasePayload(
        project="app",
        version="1.0",
        message="notes",
        artifacts=[ArtifactLink(name="File", url="https://example.com/?a=1&b=2")],
    )
    result = format_release(payload)
    # The raw & must be escaped in the HTML attribute
    assert "?a=1&b=2" not in result
    assert "?a=1&amp;b=2" in result


def test_format_release_escapes_version():
    """format_release escapes HTML special chars in version string."""
    payload = ReleasePayload(project="app", version="1.0<script>", message="notes")
    result = format_release(payload)
    assert "<script>" not in result
    assert "&lt;script&gt;" in result


def test_format_release_escapes_message():
    """format_release escapes HTML special chars in message/notes."""
    payload = ReleasePayload(project="app", version="1.0", message="<b>bold</b> notes")
    result = format_release(payload)
    assert "<b>" not in result
    assert "&lt;b&gt;" in result


# ---------------------------------------------------------------------------
# format_release — custom template
# ---------------------------------------------------------------------------

def test_format_release_custom_template():
    """format_release accepts a custom template string and uses it."""
    payload = ReleasePayload(project="myapp", version="2.0", message="notes")
    result = format_release(payload, template="{project} {version}")
    assert result == "myapp 2.0"


# ---------------------------------------------------------------------------
# Model validation
# ---------------------------------------------------------------------------

def test_artifact_link_fields():
    """ArtifactLink has name and url string fields."""
    link = ArtifactLink(name="test", url="https://example.com")
    assert link.name == "test"
    assert link.url == "https://example.com"


def test_release_payload_artifacts_defaults_to_empty_list():
    """ReleasePayload.artifacts defaults to [] when not provided."""
    payload = ReleasePayload(project="x", version="1.0", message="hi")
    assert payload.artifacts == []


def test_release_payload_accepts_artifacts():
    """ReleasePayload accepts a list of ArtifactLink objects."""
    payload = ReleasePayload(
        project="x",
        version="1.0",
        message="hi",
        artifacts=[ArtifactLink(name="file", url="https://example.com")],
    )
    assert len(payload.artifacts) == 1
    assert payload.artifacts[0].name == "file"


def test_release_payload_with_commits_only():
    """ReleasePayload accepts commits when message is omitted."""
    from bot.formatter import ReleasePayload
    payload = ReleasePayload(project="x", version="1.0", commits="- fix: bug (abc)")
    assert payload.commits == "- fix: bug (abc)"
    assert payload.message is None


def test_release_payload_with_commits_list():
    """ReleasePayload accepts commits as a list of strings."""
    from bot.formatter import ReleasePayload
    payload = ReleasePayload(project="x", version="1.0", commits=["fix: bug", "feat: new"])
    assert payload.commits == ["fix: bug", "feat: new"]


def test_release_payload_missing_both_message_and_commits_raises():
    """ReleasePayload raises ValueError if both message and commits are missing or empty."""
    from bot.formatter import ReleasePayload
    with pytest.raises(Exception):
        ReleasePayload(project="x", version="1.0")

    with pytest.raises(Exception):
        ReleasePayload(project="x", version="1.0", message="", commits="")


def test_format_commits_fallback_list():
    """format_commits_fallback formats a list of commits into bullet points."""
    from bot.formatter import format_commits_fallback
    res = format_commits_fallback(["commit 1", "- commit 2", "* commit 3"])
    assert res == "- commit 1\n- commit 2\n* commit 3"


def test_format_commits_fallback_multiline_string():
    """format_commits_fallback formats a multiline string of commits."""
    from bot.formatter import format_commits_fallback
    text = "first commit\n- second commit\n• third commit"
    res = format_commits_fallback(text)
    assert res == "- first commit\n- second commit\n• third commit"
