"""release-notify CLI — posts a release notification to the webhook."""

import argparse
import json
import os
import sys

import httpx


def main() -> None:
    """Entry point for the release-notify CLI tool."""
    parser = argparse.ArgumentParser(
        description="Post a release notification via the TG Release Bot webhook"
    )
    parser.add_argument(
        "--project",
        required=True,
        help="Project name as defined in the routing config",
    )
    parser.add_argument(
        "--version",
        required=True,
        help="Release version string e.g. 1.2.3",
    )
    parser.add_argument(
        "--message",
        required=False,
        default=None,
        help="Release notes or changelog text",
    )
    parser.add_argument(
        "--commits",
        required=False,
        default=None,
        help="Git commit log or list of commits to generate release notes from",
    )
    parser.add_argument(
        "--artifacts",
        action="append",
        default=[],
        metavar="NAME=URL",
        help="Artifact link as 'Name=URL'. Repeat for multiple artifacts.",
    )
    parser.add_argument(
        "--attachment-url",
        help="Direct URL of an attachment to send with the release message",
    )
    parser.add_argument(
        "--attachment",
        help="Path to a local file to upload as an attachment with the release message",
    )
    args = parser.parse_args()

    if not args.message and not args.commits:
        print("Error: Either --message or --commits must be specified", file=sys.stderr)
        sys.exit(1)

    webhook_url = os.environ.get("WEBHOOK_URL")
    webhook_secret = os.environ.get("WEBHOOK_SECRET")

    if not webhook_url:
        print("Error: WEBHOOK_URL environment variable is not set", file=sys.stderr)
        sys.exit(1)

    if not webhook_secret:
        print("Error: WEBHOOK_SECRET environment variable is not set", file=sys.stderr)
        sys.exit(1)

    if args.attachment and not os.path.isfile(args.attachment):
        print(f"Error: Attachment file not found: {args.attachment}", file=sys.stderr)
        sys.exit(1)

    url = webhook_url.rstrip("/") + "/webhook"
    artifacts = []
    for item in args.artifacts:
        if "=" not in item:
            print(f"Error: --artifacts value must be in 'Name=URL' format, got: {item!r}", file=sys.stderr)
            sys.exit(1)
        artifact_name, artifact_url = item.split("=", 1)
        artifacts.append({"name": artifact_name, "url": artifact_url})

    try:
        if args.attachment:
            headers = {
                "Authorization": f"Bearer {webhook_secret}",
            }
            data = {
                "project": args.project,
                "version": args.version,
                "artifacts": json.dumps(artifacts),
            }
            if args.message:
                data["message"] = args.message
            if args.commits:
                data["commits"] = args.commits
            if args.attachment_url:
                data["attachment_url"] = args.attachment_url

            with open(args.attachment, "rb") as f:
                files = {"attachment": (os.path.basename(args.attachment), f)}
                response = httpx.post(url, headers=headers, data=data, files=files, timeout=30)
        else:
            headers = {
                "Authorization": f"Bearer {webhook_secret}",
                "Content-Type": "application/json",
            }
            payload = {
                "project": args.project,
                "version": args.version,
                "artifacts": artifacts,
            }
            if args.message:
                payload["message"] = args.message
            if args.commits:
                payload["commits"] = args.commits
            if args.attachment_url:
                payload["attachment_url"] = args.attachment_url

            response = httpx.post(url, headers=headers, json=payload, timeout=30)

        print(json.dumps(response.json(), indent=2))
        if 200 <= response.status_code < 300:
            sys.exit(0)
        else:
            sys.exit(1)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

