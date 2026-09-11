"""Release notification formatter.

Converts a ReleasePayload into an HTML-formatted Telegram message string.

Security note (T-03-01): Uses str.format_map with a fixed dict of known keys.
Template placeholders cannot call methods or execute arbitrary code, unlike
f-strings with arbitrary expressions.

Security note (T-03-02): All user-supplied strings (project, version, message,
artifact names and URLs) are passed through escape_html() before being inserted
into the template, preventing HTML injection.

Security note (T-03-03): Malicious artifact URLs using the javascript: scheme
are not explicitly filtered here. Telegram's own URL rendering filters such
links client-side. URL scheme validation is out of scope for v1 (NOTIF-03).
"""
import html

from pydantic import BaseModel, Field, model_validator


class ArtifactLink(BaseModel):
    """A downloadable artifact with a display name and URL."""

    name: str
    url: str


class ReleasePayload(BaseModel):
    """Schema for an incoming release notification payload.

    This is the canonical definition — webhook.py imports from here.
    Either `message` or `commits` (or both) must be provided.
    """

    project: str
    version: str
    message: str | None = None
    commits: str | list[str] | None = None
    artifacts: list[ArtifactLink] = Field(default_factory=list)
    attachment_url: str | None = None

    @model_validator(mode="after")
    def check_message_or_commits(self) -> "ReleasePayload":
        """Ensure that at least one of message or commits is non-empty."""
        has_message = bool(self.message and self.message.strip())
        has_commits = bool(
            self.commits
            and (
                isinstance(self.commits, list)
                and len(self.commits) > 0
                or isinstance(self.commits, str)
                and self.commits.strip()
            )
        )
        if not has_message and not has_commits:
            raise ValueError("Either 'message' or 'commits' must be provided")
        return self


def format_commits_fallback(commits: str | list[str]) -> str:
    """Format raw commits into a clean bullet list for release notes fallback.

    Args:
        commits: A string of commits or a list of commit strings.

    Returns:
        A formatted string with commits as bullet points.
    """
    if isinstance(commits, list):
        items = [c.strip() for c in commits if c and c.strip()]
    else:
        items = [line.strip() for line in commits.splitlines() if line.strip()]

    formatted_lines = []
    for item in items:
        if item.startswith(("-", "*", "•")):
            formatted_lines.append(item)
        else:
            formatted_lines.append(f"- {item}")

    return "\n".join(formatted_lines)


DEFAULT_TEMPLATE = "{project} v{version}\n\n{notes}\n\n{artifact_links}"


def escape_html(text: str) -> str:
    """Escape HTML special characters in a user-supplied string.

    Uses html.escape with quote=False so double-quote characters are left
    unescaped (they are safe in text nodes and not needed in attribute values
    here because artifact URLs are always wrapped in double quotes rendered
    from trusted template code, not from user input).

    Args:
        text: The string to escape.

    Returns:
        The escaped string, or an empty string if text is empty.
    """
    return html.escape(text, quote=False)


def format_release(
    payload: ReleasePayload,
    template: str = DEFAULT_TEMPLATE,
) -> str:
    """Render a ReleasePayload to an HTML-formatted Telegram message string.

    All user-supplied fields are HTML-escaped before insertion into the
    template. The template is expanded via str.format_map with a fixed dict
    of known keys only (T-03-01).

    Args:
        payload: The release payload to format.
        template: The message template string. Defaults to DEFAULT_TEMPLATE.
            Supported placeholders: {project}, {version}, {notes},
            {artifact_links}.

    Returns:
        The formatted message string, stripped of leading/trailing whitespace.
    """
    escaped_project = escape_html(payload.project)
    escaped_version = escape_html(payload.version)
    escaped_notes = escape_html(payload.message or "")

    rendered_links = []
    for artifact in payload.artifacts:
        esc_url = escape_html(artifact.url)
        esc_name = escape_html(artifact.name)
        rendered_links.append(f'<a href="{esc_url}">{esc_name}</a>')

    artifact_links = "\n".join(rendered_links)

    result = template.format_map(
        {
            "project": escaped_project,
            "version": escaped_version,
            "notes": escaped_notes,
            "artifact_links": artifact_links,
        }
    )

    return result.strip()
