import calendar
import html
import json
from pathlib import Path

JSON_PATH = Path("data/contributions.json")
OUTPUT_PATH = Path("contrib-heatmap.svg")

CELL_SIZE = 11
CELL_GAP = 4
STEP = CELL_SIZE + CELL_GAP

LEFT_MARGIN = 44
RIGHT_MARGIN = 16
TOP_MARGIN = 34
BOTTOM_MARGIN = 14

BG_COLOR = "#ffffff"
BORDER_COLOR = "#d0d7de"
HEADER_COLOR = "#1f2328"
LABEL_COLOR = "#57606a"
EMPTY_CELL_COLOR = "#ebedf0"

WEEKDAY_LABELS = {
    1: "Mon",
    3: "Wed",
    5: "Fri",
}


def is_valid_hex_color(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 7
        and value.startswith("#")
        and all(char in "0123456789abcdefABCDEF" for char in value[1:])
    )


def render_heatmap() -> None:
    if not JSON_PATH.exists():
        raise FileNotFoundError(
            "Contributions JSON not found. Run fetch_contributions.py first."
        )

    with JSON_PATH.open("r", encoding="utf-8") as file:
        data = json.load(file)

    weeks = data.get("weeks", [])
    total = data.get("total_contributions", 0)

    if not weeks:
        raise ValueError("No contribution weeks found.")

    width = LEFT_MARGIN + len(weeks) * STEP - CELL_GAP + RIGHT_MARGIN
    height = TOP_MARGIN + 7 * STEP - CELL_GAP + BOTTOM_MARGIN

    svg = []

    svg.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" '
        f'style="max-width: 100%; height: auto;" '
        f'role="img" '
        f'aria-label="GitHub contribution heatmap">'
    )

    svg.append(f"""
    <style>
        text {{
            font-family:
                -apple-system,
                BlinkMacSystemFont,
                "Segoe UI",
                Helvetica,
                Arial,
                sans-serif;
        }}

        .header {{
            fill: {HEADER_COLOR};
            font-size: 13px;
            font-weight: 600;
        }}

        .month {{
            fill: {LABEL_COLOR};
            font-size: 10px;
        }}

        .weekday {{
            fill: {LABEL_COLOR};
            font-size: 9px;
        }}

        .cell {{
            rx: 2;
            ry: 2;
        }}
    </style>
    """)

    svg.append(
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
        f'rx="8" fill="{BG_COLOR}" stroke="{BORDER_COLOR}" stroke-width="1"/>'
    )

    # Header
    svg.append(
        f'<text x="{LEFT_MARGIN}" y="20" '
        f'class="header">'
        f'{html.escape(str(total))} contributions in the last year'
        f'</text>'
    )

    # Month labels
    for week_index, week in enumerate(weeks):
        month_start = None

        for day in week.get("days", []):
            if str(day.get("date", "")).endswith("-01"):
                month_start = day
                break

        if month_start:
            month_num = int(month_start["date"][5:7])
            month_text = calendar.month_abbr[month_num]
            x = LEFT_MARGIN + week_index * STEP

            svg.append(
                f'<text x="{x}" y="30" '
                f'class="month">'
                f'{html.escape(month_text)}'
                f'</text>'
            )

    # Weekday labels
    for weekday, label in WEEKDAY_LABELS.items():
        y = TOP_MARGIN + weekday * STEP + 8

        svg.append(
            f'<text x="10" y="{y}" '
            f'class="weekday">'
            f'{html.escape(label)}'
            f'</text>'
        )

    # Contribution squares
    for week_index, week in enumerate(weeks):
        x = LEFT_MARGIN + week_index * STEP

        for day in week.get("days", []):
            weekday = int(day["weekday"])
            y = TOP_MARGIN + weekday * STEP
            count = int(day["count"])
            color = day.get("color")

            if count == 0 or not is_valid_hex_color(color):
                color = EMPTY_CELL_COLOR

            date = html.escape(str(day["date"]))
            tooltip = f"{count} contributions on {date}"

            svg.append(
                f'<rect '
                f'x="{x}" '
                f'y="{y}" '
                f'width="{CELL_SIZE}" '
                f'height="{CELL_SIZE}" '
                f'class="cell" '
                f'fill="{color}">'
                f'<title>{html.escape(tooltip)}</title>'
                f'</rect>'
            )

    svg.append("</svg>")

    OUTPUT_PATH.write_text("\n".join(svg), encoding="utf-8")

    print("----------------------------------")
    print("Heatmap generated successfully!")
    print(f"Total contributions: {total}")
    print(f"Total weeks: {len(weeks)}")
    print(f"Output: {OUTPUT_PATH}")
    print("----------------------------------")


if __name__ == "__main__":
    render_heatmap()
