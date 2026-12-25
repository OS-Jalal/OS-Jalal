"""Draws the two parts of the profile that change: the contribution pitch and the upstream pull requests.
Run by .github/workflows/live.yml with the workflow's own token."""
import html, json, math, os, pathlib, urllib.request

USER = "OS-Jalal"
UPSTREAM = ["cyberbotics/webots", "robocup-junior/rcj-soccersim", "Wolbyte/HellLib"]
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"
MONO = "ui-monospace,SFMono-Regular,Consolas,Menlo,monospace"
BG, PANEL, LINE, TXT, DIM, Y = "#06130f", "#0b1f19", "#1d4a3c", "#eef7f3", "#8fb5a8", "#ffd23f"
LEVELS = {"NONE": "#0f2a22", "FIRST_QUARTILE": "#1f6b4f", "SECOND_QUARTILE": "#2f9e6b", "THIRD_QUARTILE": "#57cf8a", "FOURTH_QUARTILE": "#9fe6a0"}


def query(document, **variables):
    body = json.dumps({"query": document, "variables": variables}).encode()
    request = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]


def page(width, height, label, body):
    grid = f'<defs><pattern id="g" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{LINE}" opacity=".55"/></pattern></defs><rect width="{width}" height="{height}" rx="22" fill="{BG}"/><rect width="{width}" height="{height}" rx="22" fill="url(#g)"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(label)}">{grid}{body}</svg>\n'


def pitch(calendar):
    """A robot drives over the last year and collects the days with contributions."""
    weeks = calendar["weeks"][-26:]
    count = sum(day["contributionCount"] for week in weeks for day in week["contributionDays"])
    step, left, top = 43, 44, 92
    size = step - 7
    half = size / 2
    cells, stops = [], []
    for x, week in enumerate(weeks):
        column = []
        for day in week["contributionDays"]:
            px, py = left + x * step, top + day["weekday"] * step
            cells.append((px, py, day["contributionLevel"]))
            if day["contributionLevel"] != "NONE":
                column.append((px + half, py + half))
        stops += sorted(column, key=lambda p: p[1], reverse=x % 2 == 1)
    path = [(left - 30, top + 3 * step)] + stops + [(left + len(weeks) * step + 12, top + 3 * step)]
    lengths = [0.0]
    for a, b in zip(path, path[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    total, duration = lengths[-1] or 1, 26
    reached = {(p[0] - half, p[1] - half): lengths[i] / total * 0.92 for i, p in enumerate(path) if 0 < i < len(path) - 1}
    body = f'<text x="44" y="56" font-family="{MONO}" font-size="21" fill="{Y}">{count} contributions in the last six months</text>'
    for px, py, level in cells:
        t = reached.get((px, py))
        anim = f'<animate attributeName="fill" dur="{duration}s" repeatCount="indefinite" calcMode="discrete" values="{LEVELS[level]};{Y};{LEVELS["NONE"]}" keyTimes="0;{max(t, 0.001):.4f};{min(t + 0.02, 0.95):.4f}"/>' if t else ""
        body += f'<rect x="{px}" y="{py}" width="{size}" height="{size}" rx="7" fill="{LEVELS[level]}">{anim}</rect>'
    route = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in path)
    wheels = "".join(f'<rect x="-6" y="-19" width="12" height="6" rx="2" fill="#cfd8d5" transform="rotate({a})"/>' for a in (60, 180, 300))
    body += f'<g transform="scale(1)"><g transform="scale(1.6)">{wheels}<circle r="14" fill="#11161a" stroke="{Y}" stroke-width="4"/><circle r="4" fill="#ff7a1a"/></g><animateMotion dur="{duration}s" repeatCount="indefinite" path="{route}" keyPoints="0;1;1" keyTimes="0;0.92;1" calcMode="linear"/></g>'
    return page(1200, top + 7 * step + 24, f"{count} GitHub contributions in the last six months", body)


def upstream(pulls, width):
    narrow = width < 900
    row, top = (96 if narrow else 58), 92
    body = f'<text x="{28 if narrow else 44}" y="56" font-family="{MONO}" font-size="21" fill="{Y}">pull requests to other projects</text>'
    for i, pr in enumerate(pulls):
        y = top + i * row
        word, color = ("merged", "#b78bff") if pr["state"] == "MERGED" else ("in review", "#57cf8a")
        title = pr["title"] if len(pr["title"]) < (44 if narrow else 66) else pr["title"][: 42 if narrow else 64].rstrip() + "…"
        repo = f'{pr["repository"]["nameWithOwner"]} #{pr["number"]}'
        x = 28 if narrow else 44
        body += f'<rect x="{x}" y="{y}" width="{width - 2 * x}" height="{row - 10}" rx="10" fill="{PANEL}" stroke="{LINE}"/>'
        body += f'<rect x="{x + 14}" y="{y + 11}" width="118" height="28" rx="14" fill="{color}"/><text x="{x + 73}" y="{y + 31}" text-anchor="middle" font-family="{MONO}" font-size="16" font-weight="700" fill="{BG}">{word}</text>'
        if narrow:
            body += f'<text x="{x + 146}" y="{y + 31}" font-family="{MONO}" font-size="16" fill="{DIM}">{html.escape(repo)}</text><text x="{x + 14}" y="{y + 68}" font-family="{MONO}" font-size="17" fill="{TXT}">{html.escape(title)}</text>'
        else:
            body += f'<text x="{x + 150}" y="{y + 31}" font-family="{MONO}" font-size="19" fill="{TXT}">{html.escape(title)}</text><text x="{width - x - 18}" y="{y + 31}" text-anchor="end" font-family="{MONO}" font-size="16" fill="{DIM}">{html.escape(repo)}</text>'
    label = "; ".join(f'{p["title"]} ({p["repository"]["nameWithOwner"]}, {p["state"].lower()})' for p in pulls)
    return page(width, top + row * len(pulls) + 20, label, body)


def main():
    calendar = query("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{weekday contributionLevel contributionCount}}}}}}", u=USER)["user"]["contributionsCollection"]["contributionCalendar"]
    search = f"author:{USER} is:pr " + " ".join(f"repo:{r}" for r in UPSTREAM)
    found = query("query($q:String!){search(query:$q,type:ISSUE,first:30){nodes{... on PullRequest{number title state createdAt repository{nameWithOwner}}}}}", q=search)["search"]["nodes"]
    pulls = sorted((p for p in found if p.get("state") in ("OPEN", "MERGED")), key=lambda p: p["createdAt"], reverse=True)[:6]
    OUT.joinpath("pitch.svg").write_text(pitch(calendar), encoding="utf-8", newline="\n")
    if pulls:
        OUT.joinpath("upstream.svg").write_text(upstream(pulls, 1200), encoding="utf-8", newline="\n")
        OUT.joinpath("upstream-mobile.svg").write_text(upstream(pulls, 600), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
