"""Refresh the GitHub profile cards with Python 3, gh and curl."""

import base64
import json
import subprocess
import textwrap
from collections import Counter
from pathlib import Path
from string import Template
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from arcade import arcade

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
LOGIN = "rizalzaky23"
PROJECTS = [
    ("TouchLyric", "#8a2be2", "#00f2fe"),
    ("spotbot", "#00f2fe", "#8a2be2"),
    ("bot-absensi", "#8a2be2", "#ff007f"),
    ("ramaltani", "#00f2fe", "#f7df1e"),
]


def fetch_profile():
    pages = json.loads(subprocess.check_output([
        "gh", "api", "graphql", "--paginate", "--slurp",
        "-f", f"login={LOGIN}", "-F", f"query=@{HERE / 'profile.graphql'}",
    ]))
    user = pages[0]["data"]["user"]
    repos = {repo["name"]: repo for page in pages
             for repo in page["data"]["user"]["repositories"]["nodes"]}
    if len(repos) != user["repositories"]["totalCount"]:
        raise ValueError("Incomplete public repository list")
    return user, repos


def fetch_avatar(url):
    result = subprocess.check_output([
        "curl", "-fsSL", "--max-time", "30", "--retry", "2",
        "-w", "\n%{content_type}", url,
    ])
    data, mime = result.rsplit(b"\n", 1)
    if not data or mime not in (b"image/jpeg", b"image/png", b"image/webp", b"image/gif"):
        raise ValueError("Unexpected GitHub avatar response")
    return f"data:{mime.decode()};base64,{base64.b64encode(data).decode()}"


def render(template, **fields):
    source = (HERE / "templates" / f"{template}.svg").read_text(encoding="utf-8")
    svg = Template(source).substitute(fields)
    ElementTree.fromstring(svg)
    return svg


def current_streak(days):
    # Give the user until the end of today to keep yesterday's streak.
    if not days[-1]["contributionCount"]:
        days = days[:-1]
    streak = 0
    for day in reversed(days):
        if not day["contributionCount"]:
            break
        streak += 1
    return streak


def top_languages(repos):
    sizes = Counter()
    colors = {}
    for repo in repos:
        if repo["isFork"]:
            continue
        for edge in repo["languages"]["edges"]:
            lang = edge["node"]
            sizes[lang["name"]] += edge["size"]
            colors[lang["name"]] = lang["color"] or "#8b949e"
    total = sum(sizes.values())
    return [(name, colors[name], round(size * 100 / total))
            for name, size in sizes.most_common(5) if size]


def language_rows(languages):
    bars, skills = [], []
    for i, (name, color, percent) in enumerate(languages):
        if name == "Dart":
            icon = ('<circle r="10" fill="#02569B"/>'
                    '<path d="M-5 -5L3 -3L5 5L-3 3Z" fill="#00B4AB"/>'
                    '<path d="M-3 -3L5 5" stroke="#fff" stroke-width="1.2"/>')
            color = "#00f2fe"
        else:
            label = {"JavaScript": "JS", "TypeScript": "TS", "HTML": "5"}.get(name, name[:3])
            ink = "#000" if name == "JavaScript" else "#fff"
            icon = f"""<rect x="-10" y="-10" width="20" height="20" rx="4" fill="{color}"/>
        <text y="3" text-anchor="middle" font-size="9" font-weight="900" fill="{ink}">{escape(label)}</text>"""
        bars.append(f"""  <g transform="translate(42, {58 + i * 35})">
    <g transform="scale(.8)">{icon}</g>
    <text x="18" y="4" fill="#e6edf3" font-size="13" font-weight="600">{escape(name)}</text>
    <rect x="168" y="-5" width="510" height="10" rx="5" fill="#161e2e"/>
    <rect x="168" y="-5" width="{round(510 * percent / 100)}" height="10" rx="5" fill="{color}"/>
    <text x="718" y="4" text-anchor="end" fill="#8b949e" font-size="12" font-weight="600">{percent}%</text>
  </g>""")
        if i < 3:
            accent = ("#00f2fe", "#f7df1e", "#b197fc")[i]
            skills.append(f"""    <g transform="translate(43, {309 + i * 38})">
      {icon}
      <text x="17" y="4" fill="#e6edf3" font-size="13" font-weight="600">{escape(name)}</text>
      <text x="285" y="4" text-anchor="end" fill="{accent}" font-size="12.5" font-weight="700">{percent} PWR</text>
    </g>""")
    return "\n".join(skills), "\n".join(bars)


def stat_boxes(stats):
    colors = ("#388bfd", "#00f2fe", "#f7df1e", "#bc8cff", "#3fb950")
    boxes = []
    for i, (key, color) in enumerate(zip(("stars", "contributions", "commits", "repos", "followers"), colors)):
        boxes.append(f"""  <g transform="translate({35 + i * 148}, 78)">
    <rect width="138" height="80" rx="12" fill="url(#statBoxBg)" stroke="rgba(255,255,255,0.06)"/>
    <text x="16" y="24" fill="#8b949e" font-size="11" font-weight="700">{key.title()}</text>
    <text x="16" y="54" class="stat-val" fill="{color}" font-size="26" font-weight="800">{stats[key]}</text>
    <rect x="16" y="64" width="36" height="3.5" rx="2" fill="{color}"/>
  </g>""")
    return "\n".join(boxes)


def project_cards(repos):
    for i, (name, start, end) in enumerate(PROJECTS, 1):
        repo = repos.get(name, {})
        lang = repo.get("primaryLanguage") or {}
        description = (repo.get("description") or "").strip() or "A project in progress."
        if not repo:
            description = "Repository unavailable."
        lines = textwrap.wrap(description, width=46, max_lines=2, placeholder="…")
        number = f"{i:02}"
        yield f"card-{number}-{name.lower()}", render(
            "project", start=start, end=end, number=number, project=escape(name),
            line1=escape(lines[0]), line2=escape(lines[1]) if len(lines) > 1 else "",
            stars=repo.get("stargazerCount", "–"), forks=repo.get("forkCount", "–"),
            language=escape(lang.get("name", "")), color=lang.get("color") or "#8b949e",
        )


def generate(user, repos, avatar):
    collection = user["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    if not days or sum(day["contributionCount"] for day in days) != calendar["totalContributions"]:
        raise ValueError("Incomplete contribution calendar")

    stats = dict(login=escape(user["login"]), name=escape(user["name"] or user["login"]),
                 year=days[-1]["date"][:4], since=user["createdAt"][:4],
                 stars=sum(repo["stargazerCount"] for repo in repos.values()),
                 followers=user["followers"]["totalCount"], repos=len(repos),
                 commits=collection["totalCommitContributions"],
                 contributions=calendar["totalContributions"], streak=current_streak(days))
    languages = top_languages(repos.values())
    skills, bars = language_rows(languages)
    developer = "  •  ".join(escape(lang[0]) for lang in languages[:2]) + " developer" if languages else "Developer"
    # GitHub sorts by push time. Ignore this workflow's own pushes.
    latest = next((name for name, repo in repos.items()
                   if name.lower() != LOGIN and not repo["isFork"]), "")
    focus = (escape(languages[0][0]) + " developer." if languages else "Developer.")
    if latest:
        focus += " Latest public push to "
    star_label = "1 star" if stats["stars"] == 1 else f"{stats['stars']} stars"

    return {
        "stats-panel": render("stats-panel", **stats, developer=developer),
        "profile-signal": render("profile-signal", **stats, boxes=stat_boxes(stats)),
        "collector-banner": render("collector-banner", **stats, avatar=avatar,
                                   focus=focus, latest=escape(latest[:42]), star_label=star_label),
        "card-animated": render("card-animated", **stats, avatar=avatar, skills=skills),
        "powers": render("powers", bars=bars),
        "contribution-arcade-v3": render("contribution-arcade-v3", **arcade(weeks)),
        **dict(project_cards(repos)),
    }


if __name__ == "__main__":
    user, repos = fetch_profile()
    cards = generate(user, repos, fetch_avatar(user["avatarUrl"]))
    for name, svg in cards.items():
        path = ASSETS / f"{name}.svg"
        if not path.exists() or path.read_text(encoding="utf-8") != svg:
            path.write_text(svg, encoding="utf-8")
            print(f"Updated {path.name}")
