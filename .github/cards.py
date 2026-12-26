"""Draw the streak, stats, languages and profile views cards for the README.

Usage: GH_TOKEN=... [COUNT_PRIVATE=true] python3 .github/cards.py OUTPUT_FOLDER
Run by .github/workflows/cards.yml. Any API problem stops the run, so the last good cards stay up.

Contributions always count public and private work together. Stars, pull requests, repositories and
languages count private work only with COUNT_PRIVATE=true and a token that can see it; names of private
repositories are never read.

GitHub does not publish profile views. An invisible 1x1 image in the README lets komarev.com count them, and
this script reads that number; its own reads are not counted.
"""
import collections
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from xml.sax.saxutils import escape

LOGIN = "prem-raichura"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
COUNTER = f"https://komarev.com/ghpvc/?username={LOGIN}"
PUBLISHED = f"https://raw.githubusercontent.com/{LOGIN}/{LOGIN}/cards/views.svg"
FONT = "font-family=\"'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif\""
# background, numbers and titles, other text, lines and icons
STREAK = {"": ("#BFD8E3", "#1F3B49", "#38525F", "#3E6A7F"), "-dark": ("#294655", "#EFE7D5", "#BCCBD0", "#9ABBC8")}
PANEL = {"": ("#F3E9D2", "#1F3B49", "#38525F", "#3E6A7F"), "-dark": ("#203743", "#EFE7D5", "#BCCBD0", "#9ABBC8")}
FIRE = ("M1.5.67S2.24 3.32 2.24 5.47C2.24 7.53.89 9.2-1.17 9.2-3.23 9.2-4.79 7.53-4.79 5.47L-4.76 5.11C-6.78 7.51-8 10.62-8 13.99"
        "-8 18.41-4.42 22 0 22 4.42 22 8 18.41 8 13.99 8 8.6 5.41 3.79 1.5.67ZM-.29 19C-2.07 19-3.51 17.6-3.51 15.86"
        "-3.51 14.24-2.46 13.1-.7 12.74 1.07 12.38 2.9 11.53 3.92 10.16 4.31 11.45 4.51 12.81 4.51 14.2 4.51 16.85 2.36 19-.29 19Z")
# GitHub's Octicons: star, history, git-pull-request, repo, eye
ICONS = {
    "stars": "M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25zm0 2.445L6.615 5.5a.75.75 0 01-.564.41l-3.097.45 2.24 2.184a.75.75 0 01.216.664l-.528 3.084 2.769-1.456a.75.75 0 01.698 0l2.77 1.456-.53-3.084a.75.75 0 01.216-.664l2.24-2.183-3.096-.45a.75.75 0 01-.564-.41L8 2.694v.001z",
    "year": "M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z",
    "pulls": "M7.177 3.073L9.573.677A.25.25 0 0110 .854v4.792a.25.25 0 01-.427.177L7.177 3.427a.25.25 0 010-.354zM3.75 2.5a.75.75 0 100 1.5.75.75 0 000-1.5zm-2.25.75a2.25 2.25 0 113 2.122v5.256a2.251 2.251 0 11-1.5 0V5.372A2.25 2.25 0 011.5 3.25zM11 2.5h-1V4h1a1 1 0 011 1v5.628a2.251 2.251 0 101.5 0V5A2.5 2.5 0 0011 2.5zm1 10.25a.75.75 0 111.5 0 .75.75 0 01-1.5 0zM3.75 12a.75.75 0 100 1.5.75.75 0 000-1.5z",
    "repos": "M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8zM5 12.25v3.25a.25.25 0 00.4.2l1.45-1.087a.25.25 0 01.3 0L8.6 15.7a.25.25 0 00.4-.2v-3.25a.25.25 0 00-.25-.25h-3.5a.25.25 0 00-.25.25z",
    "views": "M1.679 7.932c.412-.621 1.242-1.75 2.366-2.717C5.175 4.242 6.527 3.5 8 3.5c1.473 0 2.824.742 3.955 1.715 1.124.967 1.954 2.096 2.366 2.717a.119.119 0 010 .136c-.412.621-1.242 1.75-2.366 2.717C10.825 11.758 9.473 12.5 8 12.5c-1.473 0-2.824-.742-3.955-1.715C2.92 9.818 2.09 8.69 1.679 8.068a.119.119 0 010-.136zM8 2c-1.981 0-3.67.992-4.933 2.078C1.797 5.169.88 6.423.43 7.1a1.619 1.619 0 000 1.798c.45.678 1.367 1.932 2.637 3.024C4.329 13.008 6.019 14 8 14c1.981 0 3.67-.992 4.933-2.078 1.27-1.091 2.187-2.345 2.637-3.023a1.619 1.619 0 000-1.798c-.45-.678-1.367-1.932-2.637-3.023C11.671 2.992 9.981 2 8 2zm0 8a2 2 0 100-4 2 2 0 000 4z",
}
# The label says so whenever a number leaves private work out.
LABELS = {
    False: {"stars": "Stars earned (public):", "year": "Contributions (last year):", "pulls": "Pull requests (public):", "repos": "Contributed to (public):"},
    True: {"stars": "Total stars earned:", "year": "Contributions (last year):", "pulls": "Total pull requests:", "repos": "Contributed to (last year):"},
}


def ask(query):
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query}).encode(),
        {"Authorization": "bearer " + os.environ["GH_TOKEN"], "Content-Type": "application/json", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        raise RuntimeError(answer["errors"])
    return answer["data"]


def page(url):
    request = urllib.request.Request(url, headers={"User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read().decode()


def views():
    """Profile views so far. If the counter is down, the number on the last published card, so the other cards still update."""
    try:
        return int(re.findall(r">([\d,]+)</text>", page(COUNTER))[-1].replace(",", ""))
    except (OSError, IndexError) as problem:
        print(f"::warning::View counter not readable ({problem!r}), keeping the last number")
        return int(re.search(r"Profile views: ([\d,]+)\.", page(PUBLISHED))[1].replace(",", ""))


def calendar(years):
    """Every day of the given years, as {date: contributions}, public and private together."""
    parts = " ".join(
        'y%d:contributionsCollection(from:"%d-01-01T00:00:00Z",to:"%d-12-31T23:59:59Z")'
        "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}" % (y, y, y) for y in years)
    data = ask('{user(login:"%s"){%s}}' % (LOGIN, parts))["user"]
    return {dt.date.fromisoformat(day["date"]): day["contributionCount"]
            for year in data.values() for week in year["contributionCalendar"]["weeks"] for day in week["contributionDays"]}


def profile(private):
    """Active years, the four stats, and the repositories with their languages."""
    only, search = ("", "") if private else (",privacy:PUBLIC", " is:public")
    repos, after = [], "null"
    while True:
        data = ask('''{user(login:"%s"){
            contributionsCollection{contributionYears contributionCalendar{totalContributions}}
            repositoriesContributedTo(first:1%s,contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}
            repositories(first:100,after:%s,ownerAffiliations:OWNER%s){pageInfo{hasNextPage endCursor}
              nodes{stargazerCount isFork languages(first:50){edges{size node{name color}}}}}}
          search(type:ISSUE,query:"author:%s type:pr%s"){issueCount}}''' % (LOGIN, only, after, only, LOGIN, search))
        user = data["user"]
        repos += user["repositories"]["nodes"]
        page = user["repositories"]["pageInfo"]
        if not page["hasNextPage"]:
            break
        after = json.dumps(page["endCursor"])
    if not repos:
        raise ValueError("no repositories returned")
    seen = user["contributionsCollection"]
    return seen["contributionYears"], {
        "stars": sum(r["stargazerCount"] for r in repos), "year": seen["contributionCalendar"]["totalContributions"],
        "pulls": data["search"]["issueCount"], "repos": user["repositoriesContributedTo"]["totalCount"]}, repos


def languages(repos, top=8):
    """The biggest languages by code size, forks left out, as [(name, colour, percent of all code)]."""
    size, colour = collections.Counter(), {}
    for repo in repos:
        for edge in [] if repo["isFork"] else repo["languages"]["edges"]:
            size[edge["node"]["name"]] += edge["size"]
            colour[edge["node"]["name"]] = edge["node"]["color"] or "#858585"
    total = sum(size.values())
    return [(name, colour[name], 100 * n / total) for name, n in size.most_common(top)]


def summary(days, today):
    days = {d: n for d, n in sorted(days.items()) if d <= today}
    active = [d for d, n in days.items() if n]
    if not active:
        raise ValueError("no contributions returned")
    runs = []
    for d in active:
        if runs and d - runs[-1][1] == dt.timedelta(1):
            runs[-1][1] = d
        else:
            runs.append([d, d])
    length = lambda run: (run[1] - run[0]).days + 1
    longest, last = max(runs, key=length), runs[-1]
    # A day that is not over yet cannot break the streak.
    alive = (today - last[1]).days <= 1
    current = last if alive else [today, today]
    return {"total": sum(days.values()), "first": active[0],
            "current": length(last) if alive else 0, "current_from": current[0], "current_to": current[1],
            "longest": length(longest), "longest_from": longest[0], "longest_to": longest[1]}


def day(d, today):
    return f"{d:%b} {d.day}" + ("" if d.year == today.year else f", {d.year}")


def span(start, end, today):
    return day(start, today) if start == end else f"{day(start, today)} - {day(end, today)}"


def frame(width, height, back, label, body):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
        f'aria-label="{escape(label)}" {FONT}>',
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="3" fill="{back}"/>', *body, "</svg>", ""])


def streak_card(s, today, width, colours):
    back, ink, soft, line = colours
    left, middle, right = width / 6, width / 2, width * 5 / 6

    def text(x, y, size, words, colour=ink, bold=False, cut=" - ", up=0):
        rows = [words]
        # Rough text width; labels are set a little wider than dates.
        if len(words) * size * (0.5 if size == 12 else 0.53) > width / 3 and cut in words:
            a, b = words.split(cut, 1)
            rows = [a + cut.rstrip(), b]
        body = words if len(rows) == 1 else "".join(
            f'<tspan x="{x:g}" y="{y - up + 16 * i:g}">{row}</tspan>' for i, row in enumerate(rows))
        return (f'<text x="{x:g}" y="{y:g}" text-anchor="middle" fill="{colour}" font-weight="{700 if bold else 400}" '
                f'font-size="{size}">{body}</text>')

    current, longest = span(s["current_from"], s["current_to"], today), span(s["longest_from"], s["longest_to"], today)
    label = f"{s['total']:,} contributions. Current streak {s['current']} days, {current}. Longest streak {s['longest']} days, {longest}."
    return frame(width, 195, back, label, [
        f'<mask id="m"><rect width="{width}" height="195" fill="#fff"/><ellipse cx="{middle:g}" cy="32" rx="13" ry="18"/></mask>',
        f'<path d="M{width / 3:g} 28V170M{width * 2 / 3:g} 28V170" stroke="{line}" stroke-linecap="square"/>',
        text(left, 80, 28, f"{s['total']:,}", bold=True),
        text(left, 116, 14, "Total Contributions", cut=" ", up=9),
        text(left, 146, 12, f"{day(s['first'], today)} - Present", soft),
        f'<circle cx="{middle:g}" cy="71" r="40" fill="none" stroke="{line}" stroke-width="5" mask="url(#m)"/>',
        f'<path transform="translate({middle:g} 19.5)" d="{FIRE}" fill="{line}"/>',
        text(middle, 80, 28, f"{s['current']:,}", bold=True),
        text(middle, 140, 14, "Current Streak", bold=True),
        text(middle, 166, 12, current, soft),
        text(right, 80, 28, f"{s['longest']:,}", bold=True),
        text(right, 116, 14, "Longest Streak"),
        text(right, 146, 12, longest, soft)])


def title(words, ink):
    return f'<text x="25" y="35" font-size="18" font-weight="600" fill="{ink}">{words}</text>'


def stats_card(stats, labels, colours):
    back, ink, soft, line = colours
    body = [title("GitHub stats", ink)]
    for i, (key, label) in enumerate(labels.items()):
        y = 55 + 24 * i
        body += [f'<path transform="translate(25 {y})" fill="{line}" fill-rule="evenodd" d="{ICONS[key]}"/>',
                 f'<text y="{y + 12.5}" font-size="14" font-weight="700" fill="{soft}"><tspan x="50">{label}</tspan>'
                 f'<tspan x="244">{stats[key]:,}</tspan></text>']
    return frame(419, 165, back, "GitHub stats. " + " ".join(f"{labels[k]} {stats[k]:,}." for k in labels), body)


def languages_card(langs, width, colours):
    back, ink, soft, _ = colours
    body = [title("Top languages", ink)]
    for i, (name, colour, share) in enumerate(langs):
        x, y = 25 + 150 * (i // 4), 55 + 25 * (i % 4)
        body.append(f'<circle cx="{x + 5}" cy="{y + 6}" r="5" fill="{colour}"/>'
                    f'<text x="{x + 15}" y="{y + 10}" font-size="11" fill="{soft}">{escape(name)} {share:.1f}%</text>')
    return frame(width, 165, back, "Top languages. " + ", ".join(f"{n} {p:.1f}%" for n, _, p in langs) + ".", body)


def views_card(count, width, colours):
    back, ink, _, line = colours
    # Icon, number and label sit in one centred row; the width is a close estimate.
    left = (width - (34 + 14.5 * len(f"{count:,}") + 10 + 88)) / 2
    return frame(width, 64, back, f"Profile views: {count:,}.", [
        f'<path transform="translate({left:g} 20) scale(1.5)" fill="{line}" fill-rule="evenodd" d="{ICONS["views"]}"/>',
        f'<text x="{left + 34:g}" y="41" fill="{ink}"><tspan font-size="26" font-weight="700">{count:,}</tspan>'
        f'<tspan dx="10" font-size="14">Profile views</tspan></text>'])


def cards(s, stats, langs, today, private=False, views=0):
    out = {}
    for theme in STREAK:
        out[f"streak{theme}.svg"] = streak_card(s, today, 846, STREAK[theme])
        out[f"streak{theme}-phone.svg"] = streak_card(s, today, 400, STREAK[theme])
        out[f"stats{theme}.svg"] = stats_card(stats, LABELS[private], PANEL[theme])
        out[f"languages{theme}.svg"] = languages_card(langs, 419, PANEL[theme])
        out[f"languages{theme}-phone.svg"] = languages_card(langs, 300, PANEL[theme])
        out[f"views{theme}.svg"] = views_card(views, 846, STREAK[theme])
        out[f"views{theme}-phone.svg"] = views_card(views, 400, STREAK[theme])
    return out


if __name__ == "__main__":
    now, count_private = dt.datetime.now(IST).date(), os.environ.get("COUNT_PRIVATE") == "true"
    years, numbers, repositories = profile(count_private)
    streak, top, seen = summary(calendar(years), now), languages(repositories), views()
    os.makedirs(sys.argv[1], exist_ok=True)
    for name, svg in cards(streak, numbers, top, now, count_private, seen).items():
        with open(os.path.join(sys.argv[1], name), "w", encoding="utf-8") as f:
            f.write(svg)
    print({k: str(v) for k, v in streak.items()}, numbers, [(n, round(p, 1)) for n, _, p in top], f"views {seen}", sep="\n")
