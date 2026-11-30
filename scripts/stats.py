"""Draws assets/stats-{dark,light}.svg from GitHub's own numbers. Standard library and the gh CLI only."""
import collections, json, pathlib, subprocess

USER = "Shashwat1729"
ROOT = pathlib.Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / "scripts" / "digits.json").read_text("utf-8"))
SKIP_LANGUAGES = {"Jupyter Notebook", "HTML", "CSS", "TeX"}


def ask(query, **variables):
    cmd = ["gh", "api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        cmd += ["-f", f"{key}={value}"]
    reply = json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8").stdout)
    if reply.get("errors"):
        raise SystemExit("GitHub returned an error; keeping the old picture.")
    return reply["data"]


def fetch():
    years = ask('{user(login:"%s"){contributionsCollection{contributionYears}}}' % USER)
    years = years["user"]["contributionsCollection"]["contributionYears"]
    total = 0
    for year in years:
        data = ask(
            'query($from:DateTime!,$to:DateTime!){user(login:"%s"){contributionsCollection(from:$from,to:$to)'
            "{contributionCalendar{totalContributions}}}}" % USER,
            **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"},
        )
        total += data["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    data = ask(
        '{search(query:"author:%s is:pr is:merged is:public",type:ISSUE){issueCount} '
        'user(login:"%s"){repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100)'
        "{totalCount nodes{primaryLanguage{name}}}}}" % (USER, USER)
    )
    repos = data["user"]["repositories"]
    languages = collections.Counter(
        r["primaryLanguage"]["name"] for r in repos["nodes"] if r["primaryLanguage"]
    )
    top = [name for name, _ in sorted(languages.items(), key=lambda i: (-i[1], i[0])) if name not in SKIP_LANGUAGES]
    return {
        "since": min(years),
        "contributions": total,
        "merged": data["search"]["issueCount"],
        "repos": repos["totalCount"],
        "languages": top[:3],
    }


def number(value, centre, top, delay):
    text = f"{value:,}"
    x = centre - sum(GLYPHS[c]["w"] for c in text) / 2
    parts = []
    for i, c in enumerate(text):
        dots = "".join(f'<circle cx="{x + dx:.1f}" cy="{top + dy:.1f}" r="1.75"/>' for dx, dy in GLYPHS[c]["d"])
        parts.append(f'<g class="a a{i % 2}" style="animation-delay:{delay + i * 0.07:.2f}s">{dots}</g>')
        x += GLYPHS[c]["w"]
    return "".join(parts)


def draw(stats, ink, soft, accent):
    # A figure is left out altogether while it is too small to be worth showing.
    figures = [
        (stats["contributions"], ("contributions", f"since {stats['since']}"), 500),
        (stats["merged"], ("public pull", "requests merged"), 10),
        (stats["repos"], ("public", "repositories"), 10),
    ]
    figures = [(value, label) for value, label, floor in figures if value >= floor]
    if not figures:
        raise SystemExit("Nothing to show; keeping the old picture.")
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    column = 400 / len(figures)
    body = []
    for i, (value, label) in enumerate(figures):
        centre = column * (i + 0.5)
        body.append(
            f'<g transform="translate({centre:.1f} 2) scale(.82)" fill="{ink}">{number(value, 0, 0, i * 0.18)}</g>'
        )
        for line, words in enumerate(label):
            body.append(f'<text x="{centre:.0f}" y="{62 + line * 18}" fill="{soft}">{words}</text>')
    if stats["languages"]:
        body.append(
            f'<text x="200" y="114" fill="{soft}">Mostly writing <tspan fill="{accent}" font-weight="600">'
            + " · ".join(stats["languages"])
            + "</tspan></text>"
        )
    css = (
        ".a{animation:in 1.2s cubic-bezier(.23,1,.32,1) both}"
        "@keyframes in0{from{opacity:0;transform:translateY(-14px)}}"
        "@keyframes in1{from{opacity:0;transform:translateY(14px)}}"
        ".a0{animation-name:in0}.a1{animation-name:in1}"
        "@media (prefers-reduced-motion:reduce){.a{animation:none}}"
    )
    summary = ", ".join(f"{value:,} {' '.join(label)}" for value, label in figures)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="124" viewBox="0 0 400 124" role="img" '
        f'aria-label="{summary}"><style>{css}</style><g font-family="{font}" font-size="14" text-anchor="middle">'
        + "".join(body)
        + "</g></svg>\n"
    )


def main():
    stats = fetch()
    for theme, colours in {"dark": ("#e6edf3", "#9198a1", "#a371f7"), "light": ("#1f2328", "#59636e", "#8250df")}.items():
        (ROOT / "assets" / f"stats-{theme}.svg").write_text(draw(stats, *colours), "utf-8", newline="\n")
    print(stats)


if __name__ == "__main__":
    main()
