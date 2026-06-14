"""Tests for release-notify CLI (bot.cli module)."""

import json
import pytest
from unittest.mock import patch, MagicMock
import httpx

from bot.cli import main


class TestCliSuccess:
    """Tests for successful CLI invocations."""

    def test_success_prints_json_and_exits_0(self, monkeypatch, capsys):
        """CLI prints JSON response body and exits 0 on HTTP 2xx."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"ok": True, "detail": "Sent to 1/1 channels"}

        with patch("httpx.post", return_value=mock_response):
            with patch(
                "sys.argv",
                ["release-notify", "--project", "myapp", "--version", "1.0.0", "--message", "deploy"],
            ):
                with pytest.raises(SystemExit) as exc_info:
                    main()

        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        output = json.loads(captured.out)
        assert output["ok"] is True
        assert "detail" in output


class TestCliFailure:
    """Tests for failure scenarios."""

    def test_failure_response_exits_1(self, monkeypatch, capsys):
        """CLI exits 1 when server returns non-2xx status code."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.json.return_value = {"detail": "Internal Server Error"}

        with patch("httpx.post", return_value=mock_response):
            with patch(
                "sys.argv",
                ["release-notify", "--project", "myapp", "--version", "1.0.0", "--message", "deploy"],
            ):
                with pytest.raises(SystemExit) as exc_info:
                    main()

        assert exc_info.value.code == 1

    def test_missing_webhook_url_exits_1(self, monkeypatch, capsys):
        """CLI exits 1 with clear error when WEBHOOK_URL env var is not set."""
        monkeypatch.delenv("WEBHOOK_URL", raising=False)
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        with patch(
            "sys.argv",
            ["release-notify", "--project", "myapp", "--version", "1.0.0", "--message", "deploy"],
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "WEBHOOK_URL" in captured.err

    def test_missing_webhook_secret_exits_1(self, monkeypatch, capsys):
        """CLI exits 1 with clear error when WEBHOOK_SECRET env var is not set."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.delenv("WEBHOOK_SECRET", raising=False)

        with patch(
            "sys.argv",
            ["release-notify", "--project", "myapp", "--version", "1.0.0", "--message", "deploy"],
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "WEBHOOK_SECRET" in captured.err

    def test_network_error_exits_1(self, monkeypatch, capsys):
        """CLI exits 1 when network call raises an exception."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        with patch("httpx.post", side_effect=httpx.ConnectError("Connection refused")):
            with patch(
                "sys.argv",
                ["release-notify", "--project", "myapp", "--version", "1.0.0", "--message", "deploy"],
            ):
                with pytest.raises(SystemExit) as exc_info:
                    main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Error:" in captured.err


class TestCliArtifacts:
    """Tests for --artifacts argument."""

    def test_artifacts_included_in_payload(self, monkeypatch, capsys):
        """CLI with --artifacts sends artifacts list in JSON payload."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"ok": True, "detail": "Sent to 1/1 channels"}

        captured_payload = {}

        def mock_post(url, headers, json, timeout):
            captured_payload.update(json)
            return mock_response

        with patch("httpx.post", side_effect=mock_post):
            with patch(
                "sys.argv",
                [
                    "release-notify",
                    "--project", "myapp",
                    "--version", "1.0.0",
                    "--message", "deploy",
                    "--artifacts", "Linux=https://example.com/linux",
                    "--artifacts", "macOS=https://example.com/mac",
                ],
            ):
                with pytest.raises(SystemExit) as exc_info:
                    main()

        assert exc_info.value.code == 0
        assert captured_payload["artifacts"] == [
            {"name": "Linux", "url": "https://example.com/linux"},
            {"name": "macOS", "url": "https://example.com/mac"},
        ]

    def test_artifacts_url_with_equals_in_query_string(self, monkeypatch, capsys):
        """CLI --artifacts splits on first '=' only, preserving query strings."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"ok": True, "detail": "Sent to 1/1 channels"}

        captured_payload = {}

        def mock_post(url, headers, json, timeout):
            captured_payload.update(json)
            return mock_response

        with patch("httpx.post", side_effect=mock_post):
            with patch(
                "sys.argv",
                [
                    "release-notify",
                    "--project", "myapp",
                    "--version", "1.0.0",
                    "--message", "deploy",
                    "--artifacts", "Download=https://example.com/file?a=1&b=2",
                ],
            ):
                with pytest.raises(SystemExit) as exc_info:
                    main()

        assert exc_info.value.code == 0
        assert captured_payload["artifacts"] == [
            {"name": "Download", "url": "https://example.com/file?a=1&b=2"},
        ]

    def test_artifacts_bad_format_exits_1(self, monkeypatch, capsys):
        """CLI --artifacts value without '=' prints error to stderr and exits 1."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        with patch(
            "sys.argv",
            [
                "release-notify",
                "--project", "myapp",
                "--version", "1.0.0",
                "--message", "deploy",
                "--artifacts", "bad-format-no-equals",
            ],
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Error:" in captured.err
        assert "bad-format-no-equals" in captured.err

    def test_no_artifacts_omitted_from_payload(self, monkeypatch, capsys):
        """CLI without --artifacts sends artifacts as empty list in payload."""
        monkeypatch.setenv("WEBHOOK_URL", "http://localhost:8080")
        monkeypatch.setenv("WEBHOOK_SECRET", "mysecret")

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"ok": True, "detail": "Sent to 1/1 channels"}

        captured_payload = {}

        def mock_post(url, headers, json, timeout):
            captured_payload.update(json)
            return mock_response

        with patch("httpx.post", side_effect=mock_post):
            with patch(
                "sys.argv",
                ["release-notify", "--project", "myapp", "--version", "1.0.0", "--message", "deploy"],
            ):
                with pytest.raises(SystemExit) as exc_info:
                    main()

        assert exc_info.value.code == 0
        # artifacts key should be present as empty list (or absent — either is acceptable)
        artifacts = captured_payload.get("artifacts", [])
        assert artifacts == []
