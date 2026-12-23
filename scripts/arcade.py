"""Build the two-phase spaceship animation around real contribution days."""

from datetime import date

COLORS = {
    "NONE": "#161b22", "FIRST_QUARTILE": "#0e4429",
    "SECOND_QUARTILE": "#006d32", "THIRD_QUARTILE": "#26a641",
    "FOURTH_QUARTILE": "#39d353",
}


def animate(attribute, values, times):
    key_times = ";".join(f"{t:.4f}" for t in times)
    return (f'<animate attributeName="{attribute}" dur="14s" repeatCount="indefinite" '
            f'values="{values}" keyTimes="{key_times}"/>')


def shot(target, start, show_date=False):
    x, y, day = target
    hit = start + .017
    fade = animate("opacity", "0;0;1;1;0;0", [0, start, start + .002, hit, hit + .003, 1])
    move = animate("y", f"165;165;{y};{y}", [0, start, hit, 1])
    burst = animate("r", "3;3;12;12", [0, hit, hit + .018, 1])
    flash = animate("opacity", "0;0;1;0;0", [0, hit, hit + .003, hit + .018, 1])
    result = f"""    <g transform="translate({x},0)">
      <use href="#volley" opacity="0">{fade}{move}</use>
      <circle cy="{y}" r="3" stroke="#00f2fe" stroke-width="1.5" opacity="0">{burst}{flash}</circle>
    </g>"""
    if show_date:
        label_x = max(144, min(x, 656))
        when = date.fromisoformat(day["date"])
        count = day["contributionCount"]
        label = f"{when.day} {when:%b} • {count} contribution" + ("s" if count != 1 else "")
        show = animate("opacity", "0;0;1;1;0;0", [0, hit, hit + .01, hit + .125, hit + .14, 1])
        result += f"""
    <g transform="translate({label_x},21)" opacity="0">{show}
      <text y="5" text-anchor="middle" fill="white" font-size="16" font-weight="700">{label}</text>
    </g>"""
    return result


def arcade(weeks):
    grid, active = [], []
    for column, week in enumerate(weeks):
        x = 400 + (2 * column - len(weeks) + 1) * 7
        for day in week["contributionDays"]:
            y = 41 + day["weekday"] * 17
            color = COLORS[day["contributionLevel"]]
            count = day["contributionCount"]
            grid.append(f'    <rect x="{x-5.5}" y="{y-5.5}" width="11" height="11" rx="2.5" '
                        f'fill="{color}"><title>{day["date"]} • {count}</title></rect>')
            if count:
                active.append((x, y, day))

    # Highlight the latest active day, then peaks from earlier weeks.
    highlights = active[-1:]
    for target in sorted(active, key=lambda t: -t[2]["contributionCount"]):
        if len(highlights) < 3 and all(abs(x - target[0]) >= 70 for x, _, _ in highlights):
            highlights.append(target)
    highlights.sort(key=lambda t: -t[0])

    rings = [f"""    <circle cx="{x}" cy="{y}" r="9" stroke="#39d353" stroke-width="1.5"/>
    <circle cx="{x}" cy="{y}" r="14" stroke="#39d353" opacity=".45"/>""" for x, y, _ in highlights]
    shots, path = [], []
    for i, target in enumerate(highlights):
        start = i * .18
        path.extend([(start, target[0]), (start + .14, target[0])])
        for j in range(5):
            shots.append(shot(target, start + .01 + j * .03, show_date=j == 0))

    # Keep the ship aligned with each launch as it sweeps back across the calendar.
    n = min(24, len(active))
    for i in range(n):
        target = active[round(i * (len(active) - 1) / max(n - 1, 1))]
        start = .56 + .40 * i / max(n - 1, 1)
        path.append((start, target[0]))
        shots.append(shot(target, start))
    if not path:
        path = [(0, 36), (.5, 764)]
    path.append((1, path[0][1]))
    return dict(grid="\n".join(grid), shots="\n".join(rings + shots),
                times=";".join(f"{time:.4f}" for time, _ in path),
                positions=";".join(f"{x - 13},165" for _, x in path))
