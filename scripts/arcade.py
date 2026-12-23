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


def shot(target, start, highlight):
    x, y, day = target
    hit = start + (.029 if highlight else .014)
    color = "#00f2fe" if highlight else "#ff007f"
    fade = animate("opacity", "0;0;1;1;0;0", [0, start, start + .003, hit, hit + .005, 1])
    move = animate("y", f"139;139;{y};{y}", [0, start, hit, 1])
    burst = animate("r", "3;3;18;18", [0, hit, hit + .025, 1])
    flash = animate("opacity", "0;0;1;0;0", [0, hit, hit + .005, hit + .03, 1])
    result = f"""    <g transform="translate({x},0)">
      <g opacity="0">{fade}
        <rect x="-6" width="4" height="26" rx="2" fill="{color}">{move}</rect>
        <rect x="2" width="4" height="26" rx="2" fill="{color}">{move}</rect>
        <rect x="-5" width="2" height="22" rx="1" fill="white">{move}</rect>
        <rect x="3" width="2" height="22" rx="1" fill="white">{move}</rect>
      </g>
      <circle cy="{y}" r="3" stroke="{color}" stroke-width="2" opacity="0">{burst}{flash}</circle>
      <circle cy="{y}" r="5" fill="white" opacity="0">{flash}</circle>
    </g>"""
    if highlight:
        label_x = max(98, min(x, 702))
        when = date.fromisoformat(day["date"])
        count = day["contributionCount"]
        label = f"🎯 {when.day} {when:%b} • {count} contribution" + ("s" if count != 1 else "")
        show = animate("opacity", "0;0;1;1;0;0", [0, hit, hit + .01, hit + .09, hit + .1, 1])
        result += f"""
    <g transform="translate({label_x},{y - 19})" filter="url(#badgeShadow)" opacity="0">{show}
      <rect x="-82" y="-11" width="164" height="22" rx="11" fill="#0a0f1d" stroke="{color}" stroke-width="1.5"/>
      <text y="4" text-anchor="middle" fill="white" font-size="10" font-weight="700">{label}</text>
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
        start = .03 + i * .19
        path.extend([(start - .03, target[0]), (start + .10, target[0])])
        shots.append(shot(target, start, True))

    # Sweep back through up to fourteen active days spread across the year.
    n = min(14, len(active))
    for i in range(n):
        target = active[round(i * (len(active) - 1) / max(n - 1, 1))]
        start = .59 + .28 * i / max(n - 1, 1)
        path.append((start, target[0]))
        shots.append(shot(target, start, False))
    if not path:
        path = [(0, 36), (.5, 764)]
    path.append((1, path[0][1]))
    return dict(grid="\n".join(grid), shots="\n".join(rings + shots),
                times=";".join(f"{time:.4f}" for time, _ in path),
                positions=";".join(f"{x - 13},165" for _, x in path))
