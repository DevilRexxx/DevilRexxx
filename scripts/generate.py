#!/usr/bin/env python3
"""Generate animated pixel-square GitHub Profile README SVGs in Dark & Light Cyber Purple themes."""

from __future__ import annotations

import hashlib
import html
import json
import os
import subprocess
import sys
import textwrap
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
ASSETS_DIR = ROOT / "assets"
AVATAR_PATH = ASSETS_DIR / "avatar.png"
CACHE_PATH = ASSETS_DIR / "profile_cache.json"

FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

PALETTES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#08060f",
        "card": "#0d0a17",
        "card_inner": "#130f22",
        "tile": "#120e20",
        "border": "#2a1e4a",
        "border_bright": "#6d28d9",
        "text": "#f5efff",
        "text_muted": "#9c8ec7",
        "text_dim": "#5f5285",
        "accent": "#a855f7",
        "accent_bright": "#d8b4fe",
        "accent_neon": "#e879f9",
        "accent_deep": "#4c1d95",
        "badge_bg": "#1d1436",
        "badge_border": "#4c2889",
        "levels": ["#161128", "#3b1764", "#6d28d9", "#a855f7", "#e879f9"],
        "portrait_levels": ["#151026", "#2b124c", "#7e22ce", "#c084fc", "#f3e8ff"],
        "lang_colors": ["#a855f7", "#e879f9", "#7c3aed", "#38bdf8", "#c084fc", "#64748b"],
    },
    "light": {
        "bg": "#faf7ff",
        "card": "#ffffff",
        "card_inner": "#f6f0ff",
        "tile": "#f8f4ff",
        "border": "#e2d4fc",
        "border_bright": "#8b5cf6",
        "text": "#1b0e33",
        "text_muted": "#64508f",
        "text_dim": "#9c88c4",
        "accent": "#7c3aed",
        "accent_bright": "#6d28d9",
        "accent_neon": "#a21caf",
        "accent_deep": "#ddd6fe",
        "badge_bg": "#f1e8ff",
        "badge_border": "#c4b5fd",
        "levels": ["#efe8fc", "#d8b4fe", "#a855f7", "#7c3aed", "#4c1d95"],
        "portrait_levels": ["#f1ebfc", "#3b0764", "#6d28d9", "#9333ea", "#c084fc"],
        "lang_colors": ["#7c3aed", "#c026d3", "#5b21b6", "#0284c7", "#9333ea", "#64748b"],
    },
}

# 5x7 crisp bitmap pixel font (each row is 5 bits, 7 rows)
PIXEL_FONT: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    location
    avatarUrl
    url
    followers { totalCount }
    following { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        url
        stargazerCount
        forkCount
        isPrivate
        pushedAt
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          url
          stargazerCount
          forkCount
          primaryLanguage { name color }
          languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
            edges { size node { name } }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
            weekday
          }
        }
      }
    }
  }
}
"""


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def deterministic_bucket(x: int, y: int, buckets: int = 24) -> int:
    digest = hashlib.md5(f"{x}:{y}".encode()).digest()
    return digest[0] % buckets


def build_keyframes_css(
    buckets: int = 24,
    cycle: float = 9.0,
    max_delay: float = 2.0,
    min_opacity: float = 0.08,
) -> str:
    lines = [
        "@keyframes sqBuild {",
        f"  0% {{ opacity: {min_opacity}; }}",
        "  7% { opacity: 1; }",
        "  72% { opacity: 1; }",
        f"  81% {{ opacity: {min_opacity}; }}",
        f"  100% {{ opacity: {min_opacity}; }}",
        "}",
        "@keyframes blinkCursor {",
        "  0%, 49% { opacity: 1; }",
        "  50%, 100% { opacity: 0.15; }",
        "}",
        ".cursor { animation: blinkCursor 1.1s steps(1, end) infinite; }",
    ]
    for i in range(buckets):
        delay = round((i / max(1, buckets - 1)) * max_delay, 2)
        lines.append(
            f".b{i} {{ animation: sqBuild {cycle:.1f}s ease-in-out {delay:.2f}s infinite both; }}"
        )
    return "\n    ".join(lines)


def svg_wrap(width: int, height: int, body: str, css_extra: str = "") -> str:
    css = build_keyframes_css()
    if css_extra:
        css += "\n    " + css_extra
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img">\n'
        f"  <style>\n    {css}\n  </style>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def card_frame(p: dict[str, Any], width: int, height: int, title: str, cmd: str = "", right_hint: str = "") -> str:
    parts = [
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{p["card"]}" stroke="{p["border"]}"/>',
        # subtle top highlight strip
        f'  <rect x="14" y="1" width="{width - 28}" height="1" fill="{p["border_bright"]}" opacity="0.35"/>',
    ]
    if title:
        # square icon + title + terminal command
        parts.append(f'  <rect x="20" y="16" width="10" height="10" rx="2" fill="{p["accent"]}"/>')
        parts.append(f'  <rect x="23" y="19" width="4" height="4" rx="0.8" fill="{p["accent_bright"]}"/>')
        parts.append(
            f'  <text x="38" y="25" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="13" font-weight="700">{esc(title)}</text>'
        )
        if cmd:
            cmd_x = 48 + len(title) * 8
            parts.append(
                f'  <text x="{cmd_x}" y="25" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="11.5">{esc(cmd)}</text>'
            )
    if right_hint:
        parts.append(
            f'  <text x="{width - 20}" y="25" text-anchor="end" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="11">{esc(right_hint)}</text>'
        )
    return "\n".join(parts)


def fetch_github_data(username: str) -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode()
    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "DevilRexxx-Profile-Generator",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode())
            if "errors" in data and not data.get("data"):
                raise RuntimeError(data["errors"])
            user = data["data"]["user"]
            CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            CACHE_PATH.write_text(json.dumps(user, indent=2))
            return user

    # Try gh CLI locally
    try:
        res = subprocess.run(
            ["gh", "api", "graphql", "-f", f"query={GRAPHQL_QUERY}", "-f", f"login={username}"],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )
        user = json.loads(res.stdout)["data"]["user"]
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(user, indent=2))
        return user
    except Exception:
        if CACHE_PATH.exists():
            return json.loads(CACHE_PATH.read_text())
        raise


def ensure_avatar(avatar_url: str) -> Path:
    AVATAR_PATH.parent.mkdir(parents=True, exist_ok=True)
    if avatar_url:
        try:
            req = urllib.request.Request(
                avatar_url, headers={"User-Agent": "DevilRexxx-Profile-Generator"}
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                AVATAR_PATH.write_bytes(resp.read())
        except Exception:
            if not AVATAR_PATH.exists():
                raise
    return AVATAR_PATH


def compute_stats(user: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    repos = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    total_stars = sum(r.get("stargazerCount", 0) for r in repos if not r.get("isPrivate"))

    cc = user["contributionsCollection"]
    commits = cc.get("totalCommitContributions", 0) + cc.get("restrictedContributionsCount", 0)
    prs = cc.get("totalPullRequestContributions", 0)
    issues = cc.get("totalIssueContributions", 0)

    lang_bytes: Counter[str] = Counter()
    for r in repos:
        for edge in r.get("languages", {}).get("edges", []):
            lang_bytes[edge["node"]["name"]] += edge["size"]

    total_bytes = max(1, sum(lang_bytes.values()))
    top_langs = []
    other_bytes = 0
    for idx, (name, sz) in enumerate(lang_bytes.most_common()):
        pct = sz * 100.0 / total_bytes
        if idx < 4 and pct >= 2.0:
            top_langs.append({"name": name, "pct": pct})
        else:
            other_bytes += sz
    if other_bytes > 0:
        top_langs.append({"name": "Other", "pct": other_bytes * 100.0 / total_bytes})

    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]

    max_streak = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            max_streak = max(max_streak, run)
        else:
            run = 0

    cur_streak = 0
    rev = list(reversed(days))
    if rev and rev[0]["contributionCount"] == 0:
        rev = rev[1:]
    for d in rev:
        if d["contributionCount"] > 0:
            cur_streak += 1
        else:
            break

    # Featured / pinned repos
    pinned = user.get("pinnedItems", {}).get("nodes") or []
    repo_by_name = {r["name"]: r for r in repos}
    selected: list[dict[str, Any]] = []
    seen = set()
    for r in pinned:
        if r and r["name"] not in seen:
            selected.append(r)
            seen.add(r["name"])
    for name in config.get("featured_repos", []):
        if len(selected) >= 4:
            break
        if name in repo_by_name and name not in seen:
            selected.append(repo_by_name[name])
            seen.add(name)
    for r in repos:
        if len(selected) >= 4:
            break
        if r["name"] not in seen and r.get("description"):
            selected.append(r)
            seen.add(r["name"])
    for r in repos:
        if len(selected) >= 4:
            break
        if r["name"] not in seen:
            selected.append(r)
            seen.add(r["name"])

    return {
        "commits": commits,
        "repos": total_repos,
        "stars": total_stars,
        "prs": prs,
        "issues": issues,
        "languages": top_langs,
        "calendar_total": cal["totalContributions"],
        "weeks": weeks,
        "current_streak": cur_streak,
        "longest_streak": max_streak,
        "featured": selected[:4],
        "followers": user["followers"]["totalCount"],
        "following": user["following"]["totalCount"],
    }


def render_hero(theme: str, config: dict[str, Any], user: dict[str, Any], stats: dict[str, Any]) -> str:
    p = PALETTES[theme]
    w, h = 900, 268
    parts = [card_frame(p, w, h, "", "")]

    # Subtle window dots + path in top bar
    parts.append(f'  <circle cx="24" cy="22" r="4" fill="{p["accent"]}"/>')
    parts.append(f'  <circle cx="38" cy="22" r="4" fill="{p["accent_bright"]}" opacity="0.55"/>')
    parts.append(f'  <circle cx="52" cy="22" r="4" fill="{p["border_bright"]}" opacity="0.45"/>')
    parts.append(
        f'  <text x="70" y="26" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="11.5">~/{esc(user["login"])}  •  README.md</text>'
    )
    parts.append(
        f'  <text x="{w - 22}" y="26" text-anchor="end" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="11">theme: cyber-purple ({theme})</text>'
    )
    parts.append(f'  <line x1="20" y1="38" x2="{w - 20}" y2="38" stroke="{p["border"]}" stroke-width="1"/>')

    # Pixel-square portrait (28x28)
    grid_n = 28
    cell = 6.2
    gap = 1.0
    step = cell + gap
    ox, oy = 26, 52

    im = Image.open(AVATAR_PATH).convert("L")
    # Crop 6% border to avoid tiny edge artifacts
    cw, ch = im.size
    pad_x, pad_y = int(cw * 0.06), int(ch * 0.06)
    im = im.crop((pad_x, pad_y, cw - pad_x, ch - pad_y)).resize(
        (grid_n, grid_n), Image.Resampling.LANCZOS
    )
    im = ImageEnhance.Contrast(im).enhance(1.35)

    parts.append(
        f'  <rect x="{ox - 6}" y="{oy - 6}" width="{grid_n * step + 11:.1f}" height="{grid_n * step + 11:.1f}" rx="8" fill="{p["card_inner"]}" stroke="{p["border"]}"/>'
    )

    for row in range(grid_n):
        for col in range(grid_n):
            v = im.getpixel((col, row))
            # Classify pixel: bright flame/eyes (>110), dark inner silhouette (<42), mid-noise background
            if v > 190:
                lvl = 4
            elif v > 138:
                lvl = 3
            elif v > 102:
                lvl = 2
            elif v < 42:
                lvl = 1
            else:
                lvl = 0
            x = ox + col * step
            y = oy + row * step
            fill = p["portrait_levels"][lvl]
            if lvl == 0:
                parts.append(
                    f'  <rect x="{x:.1f}" y="{y:.1f}" width="{cell - gap:.1f}" height="{cell - gap:.1f}" rx="1.2" fill="{fill}" opacity="0.45"/>'
                )
            else:
                b = deterministic_bucket(col, row, 24)
                parts.append(
                    f'  <rect class="b{b}" x="{x:.1f}" y="{y:.1f}" width="{cell - gap:.1f}" height="{cell - gap:.1f}" rx="1.2" fill="{fill}"/>'
                )

    # Pixel-square Hero Name on the right
    name = (config.get("display_name") or user.get("name") or user["login"]).upper()
    tx_start = 258
    ty_start = 58
    px = 6.2
    pgap = 1.2
    pstep = px + pgap
    cursor_x = float(tx_start)

    # Check total width; scale down slightly if long name
    total_cols = sum(len(PIXEL_FONT.get(ch, PIXEL_FONT[" "])[0]) + 1 for ch in name)
    if total_cols * pstep > 610:
        pstep = 610.0 / total_cols
        px = pstep * 0.84

    for ch in name:
        glyph = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        cols = len(glyph[0])
        for r_idx, row_bits in enumerate(glyph):
            for c_idx, bit in enumerate(row_bits):
                if bit == "1":
                    gx = cursor_x + c_idx * pstep
                    gy = ty_start + r_idx * pstep
                    # Gradient across letters from accent to neon/bright
                    progress = (gx - tx_start) / 520.0
                    if progress < 0.35:
                        col_fill = p["accent"]
                    elif progress < 0.7:
                        col_fill = p["accent_bright"] if theme == "dark" else p["accent"]
                    else:
                        col_fill = p["accent_neon"]
                    b = deterministic_bucket(int(gx), int(gy), 24)
                    parts.append(
                        f'  <rect class="b{b}" x="{gx:.1f}" y="{gy:.1f}" width="{px:.1f}" height="{px:.1f}" rx="1.3" fill="{col_fill}"/>'
                    )
        cursor_x += (cols + 1.3) * pstep

    # Tagline, meta, terminal status
    tagline = config.get("tagline") or user.get("bio") or "Full stack developer"
    location = config.get("location") or user.get("location") or f"@{user['login']}"
    status = config.get("terminal_status") or "building things out of squares"

    parts.append(
        f'  <text x="{tx_start}" y="138" fill="{p["text"]}" font-family="{FONT_SANS}" font-size="15.5" font-weight="600">{esc(tagline)}</text>'
    )
    parts.append(
        f'  <text x="{tx_start}" y="164" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="12">'
        f'{esc(location)}   •   {stats["repos"]} public repos   •   {stats["calendar_total"]} contributions (1y)</text>'
    )

    # Mini terminal command box inside hero
    parts.append(
        f'  <rect x="{tx_start}" y="184" width="612" height="58" rx="8" fill="{p["card_inner"]}" stroke="{p["border"]}"/>'
    )
    parts.append(
        f'  <text x="{tx_start + 14}" y="207" fill="{p["accent_neon"]}" font-family="{FONT_MONO}" font-size="12" font-weight="700">$ whoami</text>'
    )
    parts.append(
        f'  <text x="{tx_start + 84}" y="207" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="12">{esc(status)}</text>'
    )
    parts.append(
        f'  <text x="{tx_start + 14}" y="228" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="11.5">'
        f'&gt; top stack: {", ".join(config.get("stack", [])[:6])}</text>'
    )
    parts.append(
        f'  <rect class="cursor" x="{tx_start + 590}" y="218" width="8" height="13" rx="1.5" fill="{p["accent"]}"/>'
    )

    return svg_wrap(w, h, "\n".join(parts))


def render_about(theme: str, config: dict[str, Any]) -> str:
    p = PALETTES[theme]
    logs = config.get("about_log", [])[:6]
    w = 900
    h = 74 + len(logs) * 34
    parts = [card_frame(p, w, h, "about", "git log --graph --oneline", f"{len(logs)} commits")]
    parts.append(f'  <line x1="20" y1="38" x2="{w - 20}" y2="38" stroke="{p["border"]}" stroke-width="1"/>')

    graph_x = 36
    top_y = 58
    row_h = 34
    # Vertical git branch line
    parts.append(
        f'  <line x1="{graph_x}" y1="{top_y}" x2="{graph_x}" y2="{top_y + (len(logs) - 1) * row_h}" stroke="{p["accent_deep"]}" stroke-width="2.5"/>'
    )
    # Branch fork decoration on first node
    if len(logs) >= 2:
        parts.append(
            f'  <path d="M {graph_x} {top_y} C {graph_x + 14} {top_y + 8}, {graph_x + 14} {top_y + 24}, {graph_x} {top_y + row_h}" stroke="{p["accent"]}" stroke-width="1.8" fill="none" opacity="0.7"/>'
        )

    for idx, entry in enumerate(logs):
        y = top_y + idx * row_h
        b = (idx * 3) % 24
        node_fill = p["accent_neon"] if idx == 0 else p["accent"]
        parts.append(
            f'  <rect class="b{b}" x="{graph_x - 5}" y="{y - 5}" width="10" height="10" rx="2.5" fill="{node_fill}" stroke="{p["card"]}" stroke-width="1.5"/>'
        )
        hash_x = 58
        parts.append(
            f'  <text class="b{b}" x="{hash_x}" y="{y + 4}" fill="{p["accent_bright"] if theme == "dark" else p["accent"]}" font-family="{FONT_MONO}" font-size="12" font-weight="700">{esc(entry["hash"])}</text>'
        )
        msg_x = hash_x + 68
        branch = entry.get("branch", "")
        if branch:
            bw = len(branch) * 7.2 + 16
            parts.append(
                f'  <rect class="b{b}" x="{msg_x}" y="{y - 10}" width="{bw:.0f}" height="18" rx="4" fill="{p["badge_bg"]}" stroke="{p["badge_border"]}"/>'
            )
            parts.append(
                f'  <text class="b{b}" x="{msg_x + 8}" y="{y + 3}" fill="{p["accent_neon"]}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">({esc(branch)})</text>'
            )
            msg_x += int(bw) + 10
        parts.append(
            f'  <text class="b{b}" x="{msg_x}" y="{y + 4}" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="12">{esc(entry["message"])}</text>'
        )
        parts.append(
            f'  <text class="b{b}" x="{w - 24}" y="{y + 4}" text-anchor="end" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="11">{esc(entry["date"])}</text>'
        )

    return svg_wrap(w, h, "\n".join(parts))


def tech_glyph(name: str, cx: float, cy: float, p: dict[str, Any]) -> str:
    """Crisp vector/monogram icon inside a 26x26 box centered at (cx, cy)."""
    key = name.lower()
    accent = p["accent_bright"] if p["bg"].startswith("#0") else p["accent"]
    neon = p["accent_neon"]
    txt = p["text"]
    bg_box = f'<rect x="{cx - 14}" y="{cy - 14}" width="28" height="28" rx="6" fill="{p["badge_bg"]}" stroke="{p["badge_border"]}"/>'

    short_map = {
        "typescript": ("TS", "#3178c6"),
        "javascript": ("JS", "#eab308"),
        "kotlin": ("KT", neon),
        "html5": ("H5", "#f97316"),
        "css3": ("C3", "#38bdf8"),
        "tailwind": ("TW", "#06b6d4"),
        "react": ("RE", "#38bdf8"),
        "node.js": ("ND", "#22c55e"),
        "three.js": ("3D", accent),
        "vite": ("VT", neon),
        "sqlite": ("DB", "#60a5fa"),
        "canvas 2d": ("2D", accent),
        "webgl": ("GL", neon),
        "android": ("AD", "#22c55e"),
        "git": ("GT", "#f97316"),
        "github": ("GH", txt),
    }

    if key == "react":
        return (
            bg_box
            + f'<circle cx="{cx}" cy="{cy}" r="2.5" fill="{neon}"/>'
            + f'<ellipse cx="{cx}" cy="{cy}" rx="10" ry="4" stroke="{accent}" stroke-width="1.3" fill="none"/>'
            + f'<ellipse cx="{cx}" cy="{cy}" rx="10" ry="4" stroke="{accent}" stroke-width="1.3" fill="none" transform="rotate(60 {cx} {cy})"/>'
            + f'<ellipse cx="{cx}" cy="{cy}" rx="10" ry="4" stroke="{accent}" stroke-width="1.3" fill="none" transform="rotate(120 {cx} {cy})"/>'
        )
    if key == "three.js" or key == "webgl":
        return (
            bg_box
            + f'<polygon points="{cx},{cy - 9} {cx + 9},{cy + 7} {cx - 9},{cy + 7}" stroke="{neon}" stroke-width="1.5" fill="none"/>'
            + f'<polygon points="{cx},{cy - 3} {cx + 4.5},{cy + 5} {cx - 4.5},{cy + 5}" fill="{accent}" opacity="0.7"/>'
        )
    if key == "git":
        return (
            bg_box
            + f'<line x1="{cx - 4}" y1="{cy - 7}" x2="{cx - 4}" y2="{cy + 7}" stroke="{neon}" stroke-width="1.8"/>'
            + f'<path d="M {cx - 4} {cy - 2} L {cx + 5} {cy + 4}" stroke="{accent}" stroke-width="1.6"/>'
            + f'<circle cx="{cx - 4}" cy="{cy - 6}" r="2.3" fill="{neon}"/>'
            + f'<circle cx="{cx - 4}" cy="{cy + 6}" r="2.3" fill="{accent}"/>'
            + f'<circle cx="{cx + 5}" cy="{cy + 4}" r="2.3" fill="{accent}"/>'
        )
    if key == "sqlite":
        return (
            bg_box
            + f'<ellipse cx="{cx}" cy="{cy - 5}" rx="8" ry="3" stroke="{accent}" stroke-width="1.4" fill="none"/>'
            + f'<path d="M {cx - 8} {cy - 5} V {cy + 5} A 8 3 0 0 0 {cx + 8} {cy + 5} V {cy - 5}" stroke="{accent}" stroke-width="1.4" fill="none"/>'
            + f'<path d="M {cx - 8} {cy} A 8 3 0 0 0 {cx + 8} {cy}" stroke="{neon}" stroke-width="1.2" fill="none"/>'
        )

    code, _ = short_map.get(key, (name[:2].upper(), accent))
    return (
        bg_box
        + f'<text x="{cx}" y="{cy + 4.5}" text-anchor="middle" fill="{accent}" font-family="{FONT_MONO}" font-size="11.5" font-weight="800">{esc(code)}</text>'
    )


def render_stack(theme: str, config: dict[str, Any]) -> str:
    p = PALETTES[theme]
    items = config.get("stack", [])[:16]
    cols = 8
    rows = (len(items) + cols - 1) // cols
    w = 900
    h = 62 + rows * 82
    parts = [card_frame(p, w, h, "stack", f"ls ~/stack | wc -l  {len(items)}", "core toolkit")]
    parts.append(f'  <line x1="20" y1="38" x2="{w - 20}" y2="38" stroke="{p["border"]}" stroke-width="1"/>')

    tile_w = 98
    tile_h = 70
    gap_x = 11
    gap_y = 10
    start_x = 20
    start_y = 50

    for idx, name in enumerate(items):
        r = idx // cols
        c = idx % cols
        x = start_x + c * (tile_w + gap_x)
        y = start_y + r * (tile_h + gap_y)
        b = (idx * 2) % 24
        parts.append(f'  <g class="b{b}">')
        parts.append(
            f'    <rect x="{x}" y="{y}" width="{tile_w}" height="{tile_h}" rx="8" fill="{p["tile"]}" stroke="{p["border"]}"/>'
        )
        parts.append("    " + tech_glyph(name, x + tile_w / 2, y + 26, p))
        parts.append(
            f'    <text x="{x + tile_w / 2}" y="{y + 56}" text-anchor="middle" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="10.5" font-weight="600">{esc(name)}</text>'
        )
        parts.append("  </g>")

    return svg_wrap(w, h, "\n".join(parts))


def render_stats_langs(theme: str, stats: dict[str, Any]) -> str:
    p = PALETTES[theme]
    w, h = 900, 236
    left_w, right_w = 442, 442
    gap_mid = 16

    parts = []
    # Left panel: stats
    parts.append(
        f'  <rect x="0.5" y="0.5" width="{left_w - 1}" height="{h - 1}" rx="12" fill="{p["card"]}" stroke="{p["border"]}"/>'
    )
    parts.append(f'  <rect x="20" y="16" width="10" height="10" rx="2" fill="{p["accent"]}"/>')
    parts.append(
        f'  <text x="38" y="25" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="13" font-weight="700">stats</text>'
    )
    parts.append(
        f'  <text x="{left_w - 20}" y="25" text-anchor="end" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="11">gh api metrics</text>'
    )
    parts.append(f'  <line x1="20" y1="38" x2="{left_w - 20}" y2="38" stroke="{p["border"]}" stroke-width="1"/>')

    stat_cols = [
        ("commits", stats["commits"], max(1, stats["commits"])),
        ("repos", stats["repos"], 50),
        ("stars", stats["stars"], 50),
        ("PRs", stats["prs"], 30),
        ("issues", stats["issues"], 30),
    ]
    # Normalize relative to max value so bars look proportional & vivid
    max_ref = max(stats["commits"], stats["repos"], 30)
    col_spacing = 80
    base_x = 34
    sq = 8.2
    sq_gap = 2.4
    sq_step = sq + sq_gap
    grid_rows = 10
    grid_cols = 5
    grid_bottom_y = 200

    for idx, (label, val, _) in enumerate(stat_cols):
        cx = base_x + idx * col_spacing
        parts.append(
            f'  <text x="{cx + 24}" y="76" text-anchor="middle" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="18" font-weight="800">{val:,}</text>'
        )
        # Compute how many rows lit (at least 1 if val > 0, 0 if val == 0)
        if val <= 0:
            lit_rows = 0
        else:
            ratio = min(1.0, (val / max_ref) ** 0.55)
            lit_rows = max(2, min(grid_rows, round(ratio * grid_rows)))

        for r in range(grid_rows):
            row_from_bottom = grid_rows - 1 - r
            is_lit = row_from_bottom < lit_rows
            for c in range(grid_cols):
                sx = cx + c * sq_step
                sy = grid_bottom_y - (grid_rows - r) * sq_step
                if is_lit:
                    lvl = 4 if row_from_bottom >= lit_rows - 1 else (3 if row_from_bottom >= lit_rows // 2 else 2)
                    fill = p["levels"][lvl]
                    b = deterministic_bucket(idx * 10 + c, r, 24)
                    parts.append(
                        f'  <rect class="b{b}" x="{sx:.1f}" y="{sy:.1f}" width="{sq:.1f}" height="{sq:.1f}" rx="1.3" fill="{fill}"/>'
                    )
                else:
                    parts.append(
                        f'  <rect x="{sx:.1f}" y="{sy:.1f}" width="{sq:.1f}" height="{sq:.1f}" rx="1.3" fill="{p["levels"][0]}" opacity="0.65"/>'
                    )

        parts.append(
            f'  <text x="{cx + 24}" y="220" text-anchor="middle" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="11">{esc(label)}</text>'
        )

    # Right panel: languages
    rx = left_w + gap_mid
    parts.append(
        f'  <rect x="{rx + 0.5}" y="0.5" width="{right_w - 1}" height="{h - 1}" rx="12" fill="{p["card"]}" stroke="{p["border"]}"/>'
    )
    parts.append(f'  <rect x="{rx + 20}" y="16" width="10" height="10" rx="2" fill="{p["accent"]}"/>')
    parts.append(
        f'  <text x="{rx + 38}" y="25" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="13" font-weight="700">languages</text>'
    )
    parts.append(
        f'  <text x="{rx + right_w - 20}" y="25" text-anchor="end" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="11">by repo bytes</text>'
    )
    parts.append(f'  <line x1="{rx + 20}" y1="38" x2="{rx + right_w - 20}" y2="38" stroke="{p["border"]}" stroke-width="1"/>')

    langs = stats["languages"]
    # 12 cols x 8 rows = 96 squares mosaic
    m_cols, m_rows = 12, 8
    total_sq = m_cols * m_rows
    sq_colors: list[str] = []
    for i, lang in enumerate(langs):
        cnt = max(1, round(lang["pct"] * total_sq / 100.0))
        color = p["lang_colors"][i % len(p["lang_colors"])]
        sq_colors.extend([color] * cnt)
    while len(sq_colors) < total_sq:
        sq_colors.append(p["lang_colors"][0])
    sq_colors = sq_colors[:total_sq]

    mx0, my0 = rx + 24, 58
    msq, mgap = 15, 3.2
    mstep = msq + mgap
    # Fill column-by-column so language bands read cleanly left-to-right
    idx_sq = 0
    for c in range(m_cols):
        for r in range(m_rows):
            x = mx0 + c * mstep
            y = my0 + r * mstep
            color = sq_colors[idx_sq]
            b = deterministic_bucket(c + 40, r, 24)
            parts.append(
                f'  <rect class="b{b}" x="{x:.1f}" y="{y:.1f}" width="{msq}" height="{msq}" rx="2.5" fill="{color}"/>'
            )
            idx_sq += 1

    # Legend on the right of mosaic
    lx = rx + 266
    ly = 68
    for i, lang in enumerate(langs[:6]):
        color = p["lang_colors"][i % len(p["lang_colors"])]
        row_y = ly + i * 26
        parts.append(f'  <rect x="{lx}" y="{row_y - 10}" width="11" height="11" rx="2.5" fill="{color}"/>')
        parts.append(
            f'  <text x="{lx + 18}" y="{row_y}" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="11.5" font-weight="600">{esc(lang["name"])}</text>'
        )
        parts.append(
            f'  <text x="{rx + right_w - 22}" y="{row_y}" text-anchor="end" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="11.5">{lang["pct"]:.1f}%</text>'
        )

    return svg_wrap(w, h, "\n".join(parts))


def render_streak(theme: str, stats: dict[str, Any]) -> str:
    p = PALETTES[theme]
    w, h = 900, 206
    parts = [card_frame(p, w, h, "streak", "contributions heatmap (last 52 weeks)", f'{stats["calendar_total"]} total')]
    parts.append(f'  <line x1="20" y1="38" x2="{w - 20}" y2="38" stroke="{p["border"]}" stroke-width="1"/>')

    weeks = stats["weeks"][-52:]
    max_count = max([d["contributionCount"] for wk in weeks for d in wk["contributionDays"]] or [1])
    ox, oy = 52, 68
    sq = 9.2
    gap = 2.4
    step = sq + gap

    # Weekday labels
    for wd, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        parts.append(
            f'  <text x="20" y="{oy + wd * step + 8:.1f}" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="9.5">{lbl}</text>'
        )

    last_month = ""
    last_label_col = -4
    for c_idx, wk in enumerate(weeks):
        days = wk["contributionDays"]
        if days:
            m_name = datetime.strptime(days[0]["date"], "%Y-%m-%d").strftime("%b")
            if m_name != last_month and c_idx < len(weeks) - 2 and (c_idx - last_label_col) >= 3:
                parts.append(
                    f'  <text x="{ox + c_idx * step:.1f}" y="58" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="9.5">{m_name}</text>'
                )
                last_month = m_name
                last_label_col = c_idx
        for d in days:
            r_idx = d["weekday"]
            cnt = d["contributionCount"]
            if cnt == 0:
                lvl = 0
            else:
                ratio = cnt / max_count
                if ratio > 0.72:
                    lvl = 4
                elif ratio > 0.45:
                    lvl = 3
                elif ratio > 0.2:
                    lvl = 2
                else:
                    lvl = 1
            x = ox + c_idx * step
            y = oy + r_idx * step
            fill = p["levels"][lvl]
            if lvl == 0:
                parts.append(
                    f'  <rect x="{x:.1f}" y="{y:.1f}" width="{sq:.1f}" height="{sq:.1f}" rx="1.8" fill="{fill}"/>'
                )
            else:
                b = deterministic_bucket(c_idx, r_idx, 24)
                parts.append(
                    f'  <rect class="b{b}" x="{x:.1f}" y="{y:.1f}" width="{sq:.1f}" height="{sq:.1f}" rx="1.8" fill="{fill}"/>'
                )

    # Legend under heatmap
    lx = ox
    ly = 162
    parts.append(f'  <text x="{lx}" y="{ly + 8}" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="9.5">Less</text>')
    for i, col in enumerate(p["levels"]):
        parts.append(
            f'  <rect x="{lx + 30 + i * 13}" y="{ly}" width="9" height="9" rx="1.8" fill="{col}"/>'
        )
    parts.append(f'  <text x="{lx + 100}" y="{ly + 8}" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="9.5">More</text>')

    # Vertical divider
    div_x = 674
    parts.append(f'  <line x1="{div_x}" y1="50" x2="{div_x}" y2="{h - 16}" stroke="{p["border"]}" stroke-width="1"/>')

    # Right summary blocks
    metrics = [
        (f'{stats["calendar_total"]:,}', "total contributions", p["accent_neon"]),
        (f'{stats["current_streak"]} {"day" if stats["current_streak"] == 1 else "days"}', "current streak", p["accent_bright"] if theme == "dark" else p["accent"]),
        (f'{stats["longest_streak"]} {"day" if stats["longest_streak"] == 1 else "days"}', "longest streak", p["accent"]),
    ]
    for idx, (val, lbl, col) in enumerate(metrics):
        my = 68 + idx * 46
        parts.append(
            f'  <text x="{div_x + 22}" y="{my}" fill="{col}" font-family="{FONT_MONO}" font-size="18" font-weight="800">{esc(val)}</text>'
        )
        parts.append(
            f'  <text x="{div_x + 22}" y="{my + 16}" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="11">{esc(lbl)}</text>'
        )
        if idx < 2:
            parts.append(
                f'  <line x1="{div_x + 22}" y1="{my + 26}" x2="{w - 22}" y2="{my + 26}" stroke="{p["border"]}" stroke-width="1" opacity="0.6"/>'
            )

    return svg_wrap(w, h, "\n".join(parts))


def render_projects_header(theme: str, count: int) -> str:
    p = PALETTES[theme]
    w, h = 900, 44
    parts = [card_frame(p, w, h, "projects", f"gh repo list --top {count}", "click card to open repo")]
    return svg_wrap(w, h, "\n".join(parts))


def render_project_card(theme: str, repo: dict[str, Any], idx: int) -> str:
    p = PALETTES[theme]
    w, h = 442, 134
    b = (idx * 5) % 24
    parts = [
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{p["card"]}" stroke="{p["border"]}"/>',
        f'  <rect class="b{b}" x="16" y="1" width="64" height="2" rx="1" fill="{p["accent_neon"]}"/>',
    ]

    # Repo square icon + name + Public badge
    parts.append(f'  <rect class="b{b}" x="18" y="18" width="12" height="12" rx="3" fill="{p["accent"]}"/>')
    parts.append(f'  <rect class="b{b}" x="22" y="22" width="4" height="4" rx="1" fill="{p["card"]}"/>')
    name = repo["name"]
    parts.append(
        f'  <text x="38" y="28" fill="{p["accent_bright"] if theme == "dark" else p["accent"]}" font-family="{FONT_MONO}" font-size="14" font-weight="800">{esc(name)}</text>'
    )
    parts.append(
        f'  <rect x="{w - 68}" y="15" width="50" height="18" rx="9" fill="{p["badge_bg"]}" stroke="{p["badge_border"]}"/>'
    )
    parts.append(
        f'  <text x="{w - 43}" y="27" text-anchor="middle" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="10">Public</text>'
    )

    desc = repo.get("description") or "Interactive software project on GitHub."
    wrapped = textwrap.wrap(desc, width=54)[:2]
    if len(textwrap.wrap(desc, width=54)) > 2 and len(wrapped[1]) > 3:
        wrapped[1] = wrapped[1][:50].rstrip() + "..."
    for li, line in enumerate(wrapped):
        parts.append(
            f'  <text x="18" y="{54 + li * 18}" fill="{p["text_muted"]}" font-family="{FONT_SANS}" font-size="12.5">{esc(line)}</text>'
        )

    # Bottom language tags + star count
    langs = [e["node"]["name"] for e in repo.get("languages", {}).get("edges", [])[:3]]
    if not langs and repo.get("primaryLanguage"):
        langs = [repo["primaryLanguage"]["name"]]
    tx = 18
    for li, lname in enumerate(langs):
        tw = len(lname) * 6.8 + 18
        col = p["lang_colors"][li % len(p["lang_colors"])]
        parts.append(
            f'  <rect class="b{(b + li * 2) % 24}" x="{tx}" y="98" width="{tw:.0f}" height="20" rx="5" fill="{p["tile"]}" stroke="{p["border"]}"/>'
        )
        parts.append(f'  <rect x="{tx + 6}" y="105" width="6" height="6" rx="1.5" fill="{col}"/>')
        parts.append(
            f'  <text x="{tx + 16}" y="112" fill="{p["text"]}" font-family="{FONT_MONO}" font-size="10.5">{esc(lname)}</text>'
        )
        tx += int(tw) + 8

    stars = repo.get("stargazerCount", 0)
    parts.append(
        f'  <text x="{w - 18}" y="112" text-anchor="end" fill="{p["text_dim"]}" font-family="{FONT_MONO}" font-size="11">★ {stars}</text>'
    )

    return svg_wrap(w, h, "\n".join(parts))


def render_footer(theme: str, user: dict[str, Any]) -> str:
    p = PALETTES[theme]
    w, h = 900, 68
    parts = [card_frame(p, w, h, "", "")]
    parts.append(
        f'  <text x="22" y="29" fill="{p["accent_neon"]}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700">$ git push origin main</text>'
    )
    parts.append(
        f'  <text x="22" y="50" fill="{p["text_muted"]}" font-family="{FONT_MONO}" font-size="11.5">Writing objects: 100% (48/48), done.  Built out of squares.</text>'
    )
    parts.append(
        f'  <text x="{w - 36}" y="40" text-anchor="end" fill="{p["accent_bright"] if theme == "dark" else p["accent"]}" font-family="{FONT_MONO}" font-size="11.5">@{esc(user["login"])} • auto-updates daily</text>'
    )
    parts.append(
        f'  <rect class="cursor" x="{w - 26}" y="29" width="8" height="14" rx="1.5" fill="{p["accent"]}"/>'
    )
    return svg_wrap(w, h, "\n".join(parts))


def generate_readme(config: dict[str, Any], stats: dict[str, Any]) -> str:
    def pic(name: str, alt: str, width: str = "100%") -> str:
        w_attr = f' width="{width}"' if width else ""
        return (
            f'<picture>\n'
            f'  <source media="(prefers-color-scheme: dark)" srcset="./assets/dark/{name}">\n'
            f'  <source media="(prefers-color-scheme: light)" srcset="./assets/light/{name}">\n'
            f'  <img alt="{esc(alt)}" src="./assets/dark/{name}"{w_attr}>\n'
            f'</picture>'
        )

    def linked_pic(name: str, alt: str, url: str, width: str = "49.2%") -> str:
        return (
            f'<a href="{esc(url)}">\n'
            f'  <picture>\n'
            f'    <source media="(prefers-color-scheme: dark)" srcset="./assets/dark/{name}">\n'
            f'    <source media="(prefers-color-scheme: light)" srcset="./assets/light/{name}">\n'
            f'    <img alt="{esc(alt)}" src="./assets/dark/{name}" width="{width}">\n'
            f'  </picture>\n'
            f'</a>'
        )

    featured = stats["featured"]
    project_blocks = "\n".join(
        linked_pic(f"project-{i}.svg", r["name"], r["url"]) for i, r in enumerate(featured)
    )

    social_badges = " &nbsp; ".join(
        f'<a href="{esc(s["url"])}"><img alt="{esc(s["label"])}" src="https://img.shields.io/badge/{urllib.parse.quote(s["label"].replace("-", "--"))}-7c3aed?style=for-the-badge&logoColor=white&labelColor=130f22"></a>'
        for s in config.get("social_links", [])
    )

    return f"""<div align="center">

{pic("hero.svg", f'{config["username"]} Pixel Dashboard Hero')}

<br>

{pic("about.svg", "Git Log Timeline")}

<br>

{pic("stack.svg", "Tech Stack")}

<br>

{pic("stats-langs.svg", "GitHub Stats and Languages")}

<br>

{pic("streak.svg", "Contribution Streak Heatmap")}

<br>

{pic("projects-header.svg", "Featured Projects")}

{project_blocks}

<br><br>

{social_badges}

<br><br>

{pic("footer.svg", "Git Push Footer")}

</div>
"""


def main() -> int:
    import urllib.parse  # noqa: F401 - ensure available for generate_readme

    config = json.loads(CONFIG_PATH.read_text())
    username = config["username"]
    user = fetch_github_data(username)
    ensure_avatar(user.get("avatarUrl", ""))
    stats = compute_stats(user, config)

    for theme in ("dark", "light"):
        out_dir = ASSETS_DIR / theme
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "hero.svg").write_text(render_hero(theme, config, user, stats))
        (out_dir / "about.svg").write_text(render_about(theme, config))
        (out_dir / "stack.svg").write_text(render_stack(theme, config))
        (out_dir / "stats-langs.svg").write_text(render_stats_langs(theme, stats))
        (out_dir / "streak.svg").write_text(render_streak(theme, stats))
        (out_dir / "projects-header.svg").write_text(
            render_projects_header(theme, len(stats["featured"]))
        )
        for idx, repo in enumerate(stats["featured"]):
            (out_dir / f"project-{idx}.svg").write_text(render_project_card(theme, repo, idx))
        (out_dir / "footer.svg").write_text(render_footer(theme, user))

    (ROOT / "README.md").write_text(generate_readme(config, stats))
    print(f"Generated dark + light SVGs and README.md for {username}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
