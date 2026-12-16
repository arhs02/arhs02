"""Generate dark and light ARHS terminal profile SVG cards from GitHub stats."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ASCII_ART: tuple[str, ...] = (
    " █████╗ ██████╗ ██╗  ██╗███████╗",
    "██╔══██╗██╔══██╗██║  ██║██╔════╝",
    "███████║██████╔╝███████║███████╗",
    "██╔══██║██╔══██╗██╔══██║╚════██║",
    "██║  ██║██║  ██║██║  ██║███████║",
    "╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝",
)

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "header_bg": "#161b22",
        "border": "#30363d",
        "divider": "#21262d",
        "accent": "#58a6ff",
        "key": "#79c0ff",
        "text": "#e6edf3",
        "muted": "#8b949e",
    },
    "light": {
        "bg": "#ffffff",
        "header_bg": "#f6f8fa",
        "border": "#d0d7de",
        "divider": "#e5e9ef",
        "accent": "#0969da",
        "key": "#0550ae",
        "text": "#1f2328",
        "muted": "#656d76",
    },
}

FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER) {
      totalCount
    }
    pullRequests(states: MERGED) {
      totalCount
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
  }
}
""".strip()


@dataclass(frozen=True)
class ProfileStats:
    """GitHub profile metrics rendered on the card."""

    contributions: int
    merged_prs: int
    repositories: int


def parse_graphql_stats(payload: dict[str, Any]) -> ProfileStats:
    """Extract ProfileStats from a GitHub GraphQL response payload."""
    errors = payload.get("errors")
    if errors:
        raise ValueError(f"GitHub GraphQL returned errors: {errors}")

    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("GitHub GraphQL response missing 'data' object")

    user = data.get("user")
    if not isinstance(user, dict):
        raise ValueError("GitHub GraphQL response missing 'user' object")

    contributions = int(user["contributionsCollection"]["contributionCalendar"]["totalContributions"])
    merged_prs = int(user["pullRequests"]["totalCount"])
    repositories = int(user["repositories"]["totalCount"])
    return ProfileStats(
        contributions=contributions,
        merged_prs=merged_prs,
        repositories=repositories,
    )


def fetch_github_stats(username: str, token: str, timeout: int = 15) -> ProfileStats:
    """Fetch contribution, merged PR, and repo counts from GitHub GraphQL API."""
    body = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        method="POST",
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "arhs02-profile-card",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return parse_graphql_stats(payload)


def render_svg(
    stats: ProfileStats,
    theme: str,
    *,
    role: str = "Full Stack Engineer @ Blovo",
    focus: str = "AI Agents · Backend · Mobile",
    stack: str = "Python · TypeScript · Swift · FastAPI",
    location: str = "San Francisco · MS AI/ML @ UB",
) -> str:
    """Render a deterministic dark or light ARHS terminal profile SVG."""
    if theme not in THEMES:
        raise ValueError(f"Unknown theme '{theme}'. Expected one of: {', '.join(THEMES)}")

    palette = THEMES[theme]
    ascii_ys = (84, 101, 118, 135, 152, 169)
    ascii_lines = "\n".join(
        f'  <text x="30" y="{y}" font-family="{FONT_MONO}" font-size="14" '
        f'fill="{palette["accent"]}" xml:space="preserve">{escape(line)}</text>'
        for y, line in zip(ascii_ys, ASCII_ART)
    )

    github_summary = f"{stats.contributions:,} contribs (1y) · {stats.merged_prs:,} PRs · {stats.repositories:,} repos"
    rows = (
        ("Role", role),
        ("Focus", focus),
        ("Stack", stack),
        ("GitHub", github_summary),
        ("Based in", location),
    )
    row_ys = (82, 109, 136, 163, 190)
    info_lines = "\n".join(
        f'  <text x="376" y="{y}" font-family="{FONT_MONO}" font-size="13" font-weight="600" '
        f'fill="{palette["key"]}">{escape(label)}</text>\n'
        f'  <text x="468" y="{y}" font-family="{FONT_SANS}" font-size="13" '
        f'fill="{palette["text"]}">{escape(value)}</text>'
        for y, (label, value) in zip(row_ys, rows)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="224" viewBox="0 0 840 224" role="img" aria-label="arhs02 terminal profile card">
  <defs>
    <clipPath id="header-clip">
      <rect x="0.5" y="0.5" width="839" height="223" rx="10"/>
    </clipPath>
  </defs>

  <rect x="0.5" y="0.5" width="839" height="223" rx="10" fill="{palette["bg"]}" stroke="{palette["border"]}"/>

  <g clip-path="url(#header-clip)">
    <rect x="0.5" y="0.5" width="839" height="34" fill="{palette["header_bg"]}"/>
    <line x1="0.5" y1="34.5" x2="839.5" y2="34.5" stroke="{palette["divider"]}"/>
  </g>

  <circle cx="20" cy="17" r="5" fill="#ff5f56" fill-opacity="0.85"/>
  <circle cx="36" cy="17" r="5" fill="#ffbd2e" fill-opacity="0.85"/>
  <circle cx="52" cy="17" r="5" fill="#27c93f" fill-opacity="0.85"/>
  <text x="72" y="21.5" font-family="{FONT_MONO}" font-size="12" fill="{palette["muted"]}">arhs02@github — ~</text>

{ascii_lines}
  <text x="30" y="196" font-family="{FONT_MONO}" font-size="11.5" fill="{palette["muted"]}">abdul rahman hussain siddique</text>

  <line x1="352" y1="54" x2="352" y2="204" stroke="{palette["divider"]}"/>

{info_lines}
</svg>
"""


def _resolve_token(cli_token: str | None) -> str | None:
    """Resolve GitHub token from CLI flag, PROFILE_TOKEN, or GITHUB_TOKEN."""
    for candidate in (cli_token, os.environ.get("PROFILE_TOKEN"), os.environ.get("GITHUB_TOKEN")):
        if candidate and candidate.strip():
            return candidate.strip()
    return None


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint to generate dark and light SVG profile cards."""
    parser = argparse.ArgumentParser(description="Generate arhs02 GitHub profile SVG cards.")
    parser.add_argument("--username", default="arhs02", help="GitHub username to query.")
    parser.add_argument("--output-dir", default="assets", help="Directory to write SVG files into.")
    parser.add_argument("--token", default=None, help="GitHub token (defaults to PROFILE_TOKEN or GITHUB_TOKEN).")
    parser.add_argument("--contributions", type=int, default=None, help="Manual contributions override.")
    parser.add_argument("--prs", type=int, default=None, help="Manual merged PRs override.")
    parser.add_argument("--repos", type=int, default=None, help="Manual repositories override.")
    args = parser.parse_args(argv)

    manual_values = (args.contributions, args.prs, args.repos)
    if all(v is not None for v in manual_values):
        stats = ProfileStats(
            contributions=args.contributions,
            merged_prs=args.prs,
            repositories=args.repos,
        )
    elif any(v is not None for v in manual_values):
        print("Error: --contributions, --prs, and --repos must all be provided together.", file=sys.stderr)
        return 1
    else:
        token = _resolve_token(args.token)
        if not token:
            print(
                "Error: No GitHub token provided. Pass --token or set PROFILE_TOKEN / GITHUB_TOKEN.",
                file=sys.stderr,
            )
            return 1
        stats = fetch_github_stats(args.username, token)

    rendered = {
        "arhs-dark.svg": render_svg(stats, "dark"),
        "arhs-light.svg": render_svg(stats, "light"),
    }

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, content in rendered.items():
        target = output_dir / filename
        tmp = output_dir / f".{filename}.tmp"
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(target)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
