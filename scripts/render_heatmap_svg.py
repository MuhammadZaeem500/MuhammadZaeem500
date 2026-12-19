import calendar
import html
import json
import re
from pathlib import Path


JSON_PATH = Path("data/contributions.json")
OUTPUT_PATH = Path("contrib-heatmap.svg")
README_PATH = Path("README.md")

START_MARKER = "<!-- CONTRIB_COUNT_START -->"
END_MARKER = "<!-- CONTRIB_COUNT_END -->"

CELL_SIZE = 10
CELL_GAP = 3
STEP = CELL_SIZE + CELL_GAP

CARD_TOP = 28
CARD_PADDING_X = 20
CARD_PADDING_TOP = 16
CARD_PADDING_BOTTOM = 14

WEEKDAY_COL_WIDTH = 32
MONTH_ROW_HEIGHT = 18
FOOTER_HEIGHT = 24

GRID_LEFT = CARD_PADDING_X + WEEKDAY_COL_WIDTH
GRID_TOP = CARD_TOP + CARD_PADDING_TOP + MONTH_ROW_HEIGHT

WEEKDAY_LABELS = {
    1: "Mon",
    3: "Wed",
    5: "Fri",
}

GITHUB_LIGHT_COLORS = [
    "#EBEDF0",
    "#9BE9A8",
    "#40C463",
    "#30A14E",
    "#216E39",
]

DARK_TO_LIGHT_MAP = {
    "#161B22": "#EBEDF0",
    "#0E4429": "#9BE9A8",
    "#006D32": "#40C463",
    "#26A641": "#30A14E",
    "#39D353": "#216E39",
}


def resolve_light_color(day):
    raw_color = str(day.get("color", "")).upper()
    if raw_color in DARK_TO_LIGHT_MAP:
        return DARK_TO_LIGHT_MAP[raw_color]

    if (
        len(raw_color) == 7
        and raw_color.startswith("#")
        and all(c in "0123456789ABCDEF" for c in raw_color[1:])
    ):
        return raw_color

    count = int(day.get("count", 0))
    if count <= 0:
        return GITHUB_LIGHT_COLORS[0]
    if count <= 3:
        return GITHUB_LIGHT_COLORS[1]
    if count <= 6:
        return GITHUB_LIGHT_COLORS[2]
    if count <= 9:
        return GITHUB_LIGHT_COLORS[3]
    return GITHUB_LIGHT_COLORS[4]


def sync_readme_contribution_count(total: int) -> bool:
    if not README_PATH.exists():
        return False

    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(START_MARKER)}).*?({re.escape(END_MARKER)})",
        flags=re.DOTALL,
    )
    updated, count = pattern.subn(rf"\g<1>{total}\g<2>", content, count=1)
    if count == 0:
        print(
            f"Warning: {START_MARKER} / {END_MARKER} "
            f"not found in {README_PATH}."
        )
        return False

    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated README.md contribution count to {total}.")
        return True

    return False


def render_heatmap():
    if not JSON_PATH.exists():
        raise FileNotFoundError(
            "Contributions JSON not found. "
            "Run fetch_contributions.py first."
        )

    with JSON_PATH.open("r", encoding="utf-8") as file:
        data = json.load(file)

    weeks = data.get("weeks", [])
    total = data.get("total_contributions", 0)

    if not weeks:
        raise ValueError("No contribution weeks found.")

    grid_width = len(weeks) * STEP - CELL_GAP
    grid_height = 7 * STEP - CELL_GAP

    card_width = (
        WEEKDAY_COL_WIDTH
        + grid_width
        + CARD_PADDING_X * 2
    )
    card_height = (
        CARD_PADDING_TOP
        + MONTH_ROW_HEIGHT
        + grid_height
        + FOOTER_HEIGHT
        + CARD_PADDING_BOTTOM
    )

    total_width = card_width
    total_height = CARD_TOP + card_height

    svg = []

    svg.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {total_width} {total_height}" '
        f'width="100%" height="auto" '
        f'role="img" '
        f'aria-label="GitHub contribution graph">'
    )

    svg.append("""
    <style>
        text {
            font-family:
                -apple-system,
                BlinkMacSystemFont,
                "Segoe UI",
                "Noto Sans",
                Helvetica,
                Arial,
                sans-serif;
        }

        .header {
            fill: #1F2328;
            font-size: 14px;
            font-weight: 400;
        }

        .label {
            fill: #1F2328;
            font-size: 10px;
            font-weight: 400;
        }

        .footer-text {
            fill: #656D76;
            font-size: 10px;
            font-weight: 400;
        }

        .cell {
            rx: 2;
            ry: 2;
            stroke: rgba(27, 31, 36, 0.06);
            stroke-width: 1;
            shape-rendering: geometricPrecision;
        }
    </style>
    """)

    # Outer header above card
    svg.append(
        f'<text x="0" y="18" class="header">'
        f'{total} contributions in the last year'
        f'</text>'
    )

    # White rounded card border
    svg.append(
        f'<rect x="0.5" y="{CARD_TOP + 0.5}" '
        f'width="{card_width - 1}" height="{card_height - 1}" '
        f'rx="6" fill="#FFFFFF" stroke="#D0D7DE"/>'
    )

    # Month labels inside card above grid
    month_y = CARD_TOP + CARD_PADDING_TOP + 11
    for week_index, week in enumerate(weeks):
        month_start = None
        for day in week["days"]:
            if day["date"].endswith("-01"):
                month_start = day
                break

        if month_start:
            month_num = int(month_start["date"][5:7])
            month_text = calendar.month_abbr[month_num]
            x = GRID_LEFT + week_index * STEP

            svg.append(
                f'<text x="{x}" y="{month_y}" class="label">'
                f'{month_text}'
                f'</text>'
            )

    # Weekday labels (Mon, Wed, Fri)
    for weekday, label in WEEKDAY_LABELS.items():
        y = GRID_TOP + weekday * STEP + 9
        svg.append(
            f'<text x="{CARD_PADDING_X}" y="{y}" class="label">'
            f'{label}'
            f'</text>'
        )

    # Contribution squares
    for week_index, week in enumerate(weeks):
        x = GRID_LEFT + week_index * STEP

        for day in week["days"]:
            weekday = int(day["weekday"])
            y = GRID_TOP + weekday * STEP
            color = resolve_light_color(day)

            count = int(day["count"])
            date = html.escape(day["date"])
            tooltip = f"{count} contributions on {date}"

            svg.append(
                f'<rect x="{x}" y="{y}" '
                f'width="{CELL_SIZE}" height="{CELL_SIZE}" '
                f'class="cell" fill="{color}">'
                f'<title>{html.escape(tooltip)}</title>'
                f'</rect>'
            )

    # Footer legend on bottom-right: "Less [5 boxes] More"
    footer_y = GRID_TOP + grid_height + 20
    legend_right = GRID_LEFT + grid_width
    more_x = legend_right - 25
    svg.append(
        f'<text x="{more_x}" y="{footer_y}" class="footer-text">'
        f'More'
        f'</text>'
    )

    boxes_total_width = 5 * CELL_SIZE + 4 * CELL_GAP
    boxes_start_x = more_x - 6 - boxes_total_width
    box_y = footer_y - 8

    for idx, swatch_color in enumerate(GITHUB_LIGHT_COLORS):
        bx = boxes_start_x + idx * STEP
        svg.append(
            f'<rect x="{bx}" y="{box_y}" '
            f'width="{CELL_SIZE}" height="{CELL_SIZE}" '
            f'class="cell" fill="{swatch_color}"/>'
        )

    less_x = boxes_start_x - 28
    svg.append(
        f'<text x="{less_x}" y="{footer_y}" class="footer-text">'
        f'Less'
        f'</text>'
    )

    svg.append("</svg>")

    OUTPUT_PATH.write_text("\n".join(svg), encoding="utf-8")
    sync_readme_contribution_count(int(total))

    print("----------------------------------")
    print("Heatmap generated successfully!")
    print(f"Total contributions: {total}")
    print(f"Total weeks: {len(weeks)}")
    print(f"Output: {OUTPUT_PATH}")
    print("----------------------------------")


if __name__ == "__main__":
    render_heatmap()
