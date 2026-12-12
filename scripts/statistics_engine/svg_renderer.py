"""
Statistics SVG Rendering Engine.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0

Responsibilities:
- GitHub statistics cards
- Programming language distribution
- Contribution streak cards
- Contribution activity heatmap
- Dark and light theme rendering
- XML-safe SVG generation
"""

from __future__ import annotations

from datetime import date, timedelta
from html import escape
from xml.etree import ElementTree

from .models import StatisticsSnapshot
from .themes import Theme, get_theme, get_contribution_color


# =========================================================
# 01. SVG Configuration
# =========================================================

SVG_NAMESPACE = "http://www.w3.org/2000/svg"

CARD_WIDTH = 480
CARD_HEIGHT = 330

WIDE_CARD_WIDTH = 980
STREAK_HEIGHT = 210
ACTIVITY_HEIGHT = 270

PADDING = 24


# =========================================================
# 02. SVG Renderer
# =========================================================

class SVGRenderer:

    def __init__(self, theme: str = "dark") -> None:

        self.theme: Theme = get_theme(theme)

    # =====================================================
    # 03. Formatting Helpers
    # =====================================================

    @staticmethod
    def safe(value: object) -> str:

        return escape(str(value), quote=True)

    @staticmethod
    def format_number(value: int | None) -> str:

        if value is None:
            return "N/A"

        return f"{value:,}"

    @staticmethod
    def format_date(value: date | None) -> str:

        if value is None:
            return "N/A"

        return value.strftime("%b %d, %Y")

    @staticmethod
    def format_date_range(
        start: date | None,
        end: date | None,
    ) -> str:

        if start is None or end is None:
            return "No active streak"

        return (
            f"{start.strftime('%b %d, %Y')} - "
            f"{end.strftime('%b %d, %Y')}"
        )

    # =====================================================
    # 04. SVG Primitives
    # =====================================================

    def text(
        self,
        x: float,
        y: float,
        value: object,
        size: int = 14,
        color: str | None = None,
        weight: int = 400,
        anchor: str = "start",
    ) -> str:

        fill = color or self.theme.text

        return (
            f'<text x="{x}" y="{y}" '
            f'font-family="{self.safe(self.theme.font_family)}" '
            f'font-size="{size}" '
            f'font-weight="{weight}" '
            f'text-anchor="{anchor}" '
            f'fill="{fill}">'
            f'{self.safe(value)}'
            f'</text>'
        )

    def rectangle(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        fill: str,
        radius: float = 0,
        stroke: str = "none",
        stroke_width: float = 0,
    ) -> str:

        return (
            f'<rect x="{x}" y="{y}" '
            f'width="{max(0, width)}" '
            f'height="{max(0, height)}" '
            f'rx="{radius}" '
            f'fill="{fill}" '
            f'stroke="{stroke}" '
            f'stroke-width="{stroke_width}"/>'
        )

    def circle(
        self,
        x: float,
        y: float,
        radius: float,
        fill: str,
    ) -> str:

        return (
            f'<circle cx="{x}" cy="{y}" '
            f'r="{radius}" fill="{fill}"/>'
        )

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str | None = None,
        width: float = 1,
    ) -> str:

        return (
            f'<line x1="{x1}" y1="{y1}" '
            f'x2="{x2}" y2="{y2}" '
            f'stroke="{color or self.theme.divider}" '
            f'stroke-width="{width}"/>'
        )

    # =====================================================
    # 05. SVG Icons
    # =====================================================

    ICONS = {

        "star": (
            '<path d="M12 2L15 8L22 9L17 14'
            'L18 21L12 18L6 21L7 14L2 9L9 8Z"/>'
        ),

        "commit": (
            '<circle cx="12" cy="12" r="5"/>'
            '<path d="M2 12H7M17 12H22"/>'
        ),

        "pull-request": (
            '<circle cx="6" cy="5" r="3"/>'
            '<circle cx="6" cy="19" r="3"/>'
            '<circle cx="18" cy="19" r="3"/>'
            '<path d="M6 8V16M18 16V8L14 4'
            'M14 4H20M14 4V10"/>'
        ),

        "issue": (
            '<circle cx="12" cy="12" r="9"/>'
            '<path d="M12 7V13M12 17H12.01"/>'
        ),

        "repository": (
            '<rect x="4" y="3" width="16" '
            'height="18" rx="2"/>'
            '<path d="M8 3V21M11 8H17M11 12H17"/>'
        ),

        "fork": (
            '<circle cx="5" cy="5" r="3"/>'
            '<circle cx="19" cy="5" r="3"/>'
            '<circle cx="12" cy="19" r="3"/>'
            '<path d="M5 8V10Q5 13 12 13'
            'M19 8V10Q19 13 12 13V16"/>'
        ),

        "review": (
            '<rect x="3" y="3" width="18" '
            'height="18" rx="3"/>'
            '<path d="M7 12L10 15L17 8"/>'
        ),

        "activity": (
            '<path d="M2 12H7L10 4L14 20'
            'L17 12H22"/>'
        ),

        "code": (
            '<path d="M8 6L2 12L8 18'
            'M16 6L22 12L16 18'
            'M14 3L10 21"/>'
        ),

        "calendar": (
            '<rect x="3" y="5" width="18" '
            'height="16" rx="2"/>'
            '<path d="M7 2V8M17 2V8M3 10H21"/>'
        ),

        "flame": (
            '<path d="M12 2C14 8 20 10 20 16'
            'A8 8 0 0 1 4 16'
            'C4 11 8 8 12 2Z"/>'
            '<path d="M12 13C15 16 15 19 12 21'
            'C9 19 9 16 12 13Z"/>'
        ),
    }

    def icon(
        self,
        name: str,
        x: float,
        y: float,
        size: float = 18,
        color: str | None = None,
    ) -> str:

        shape = self.ICONS.get(name)

        if shape is None:
            raise ValueError(f"Unknown SVG icon: {name}")

        scale = size / 24

        return (
            f'<g transform="translate({x} {y}) '
            f'scale({scale})" '
            f'fill="none" '
            f'stroke="{color or self.theme.highlight}" '
            f'stroke-width="1.7" '
            f'stroke-linecap="round" '
            f'stroke-linejoin="round">'
            f'{shape}'
            f'</g>'
        )

    # =====================================================
    # 06. SVG Document
    # =====================================================

    def document(
        self,
        width: int,
        height: int,
        title: str,
        description: str,
        content: list[str],
    ) -> str:

        background = self.rectangle(
            x=0.75,
            y=0.75,
            width=width - 1.5,
            height=height - 1.5,
            fill=self.theme.background,
            radius=self.theme.border_radius,
            stroke=self.theme.border,
            stroke_width=1.5,
        )

        svg = "\n".join([

            f'<svg xmlns="{SVG_NAMESPACE}" '
            f'width="{width}" '
            f'height="{height}" '
            f'viewBox="0 0 {width} {height}" '
            f'role="img" '
            f'aria-labelledby="title description">',

            f'<title id="title">'
            f'{self.safe(title)}'
            f'</title>',

            f'<desc id="description">'
            f'{self.safe(description)}'
            f'</desc>',

            background,

            *content,

            "</svg>",
        ])

        self.validate(svg)

        return svg

    # =====================================================
    # 07. SVG Validation
    # =====================================================

    @staticmethod
    def validate(svg: str) -> None:

        root = ElementTree.fromstring(svg)

        if root.tag != f"{{{SVG_NAMESPACE}}}svg":

            raise ValueError(
                "Generated document is not a valid SVG."
            )

        if not root.get("viewBox"):

            raise ValueError(
                "SVG viewBox is missing."
            )

    # =====================================================
    # 08. Shared Header
    # =====================================================

    def header(
        self,
        title: str,
        subtitle: str,
        icon_name: str,
        width: int,
    ) -> list[str]:

        return [

            self.icon(
                icon_name,
                PADDING,
                22,
                24,
            ),

            self.text(
                PADDING + 36,
                38,
                title,
                size=20,
                color=self.theme.heading,
                weight=700,
            ),

            self.text(
                PADDING,
                60,
                subtitle,
                size=11,
                color=self.theme.muted,
            ),

            self.line(
                PADDING,
                74,
                width - PADDING,
                74,
            ),
        ]

    # =====================================================
    # 09. Shared Footer
    # =====================================================

    def footer(
        self,
        width: int,
        height: int,
        snapshot: StatisticsSnapshot,
    ) -> list[str]:

        return [

            self.line(
                PADDING,
                height - 35,
                width - PADDING,
                height - 35,
            ),

            self.text(
                PADDING,
                height - 15,
                "MY ENGINEERING JOURNEY",
                size=9,
                color=self.theme.muted,
                weight=600,
            ),

            self.text(
                width - PADDING,
                height - 15,
                f"Updated {snapshot.generated_date}",
                size=9,
                color=self.theme.muted,
                anchor="end",
            ),
        ]

    def repository_coverage_note(
        self,
        snapshot: StatisticsSnapshot,
        y: int,
    ) -> str:
        coverage = snapshot.repository_coverage

        if coverage is None:
            label = "Repository coverage unavailable"
        elif not coverage.eligible_repositories:
            label = "No eligible repositories"
        else:
            label = (
                f"{coverage.included_repositories:,}/"
                f"{coverage.eligible_repositories:,} eligible repos included"
                f" | {coverage.excluded_repository_count:,} excluded"
            )

        return self.text(
            PADDING, y, label, size=10,
            color=self.theme.muted,
        )

    # =====================================================
    # 10. Statistics Row
    # =====================================================

    def statistics_row(
        self,
        label: str,
        value: int | None,
        icon_name: str,
        y: int,
        width: int,
    ) -> list[str]:

        return [

            self.icon(
                icon_name,
                PADDING,
                y - 14,
                18,
            ),

            self.text(
                PADDING + 30,
                y,
                label,
                size=13,
                weight=500,
            ),

            self.text(
                width - PADDING,
                y,
                self.format_number(value),
                size=14,
                color=self.theme.highlight,
                weight=700,
                anchor="end",
            ),
        ]

    # =====================================================
    # 11. GitHub Statistics Card
    # =====================================================

    def render_github_stats(
        self,
        snapshot: StatisticsSnapshot,
    ) -> str:

        width = CARD_WIDTH
        height = CARD_HEIGHT

        stats = snapshot.statistics

        content = self.header(
            title="GitHub Statistics",
            subtitle=(
                f"Account contributions: {snapshot.contribution_start_date} to "
                f"{snapshot.contribution_end_date}"
                if snapshot.contribution_start_date is not None
                and snapshot.contribution_end_date is not None
                else "Included public repos / account contributions"
            ),
            icon_name="activity",
            width=width,
        )

        rows = (

            (
                "Repository Stars",
                stats.total_stars,
                "star",
            ),

            (
                "Commit Contributions",
                stats.total_commits,
                "commit",
            ),

            (
                "Pull Request Contributions",
                stats.total_pull_requests,
                "pull-request",
            ),

            (
                "Issue Contributions",
                stats.total_issues,
                "issue",
            ),

            (
                "Included Public Repositories",
                stats.total_repositories,
                "repository",
            ),

            (
                "Repository Forks",
                stats.total_forks,
                "fork",
            ),

            (
                "Pull Request Reviews",
                stats.total_reviews,
                "review",
            ),
        )

        for index, row in enumerate(rows):

            label, value, icon_name = row

            content.extend(

                self.statistics_row(
                    label=label,
                    value=value,
                    icon_name=icon_name,
                    y=96 + index * 25,
                    width=width,
                )
            )

        content.append(self.repository_coverage_note(snapshot, height - 47))

        content.extend(
            self.footer(width, height, snapshot)
        )

        return self.document(
            width=width,
            height=height,
            title=f"{snapshot.user.username} GitHub Statistics",
            description=snapshot.data_scope,
            content=content,
        )

    # =====================================================
    # 12. Language Distribution Card
    # =====================================================

    def render_top_languages(
        self,
        snapshot: StatisticsSnapshot,
    ) -> str:

        width = CARD_WIDTH
        height = max(CARD_HEIGHT, 228 + ((len(snapshot.languages) + 1) // 2) * 34)

        languages = snapshot.languages

        content = self.header(
            title="Top Languages",
            subtitle="Included public repository code bytes",
            icon_name="code",
            width=width,
        )

        if not languages:

            content.append(

                self.text(
                    width / 2,
                    155,
                    "No language data available",
                    size=14,
                    color=self.theme.muted,
                    anchor="middle",
                )
            )

        else:

            bar_x = PADDING
            bar_y = 91
            bar_width = width - PADDING * 2
            bar_height = 12

            content.append(

                self.rectangle(
                    bar_x,
                    bar_y,
                    bar_width,
                    bar_height,
                    self.theme.track,
                    radius=6,
                )
            )

            content.append(

                '<defs>'
                '<clipPath id="language-bar">'
                f'<rect x="{bar_x}" y="{bar_y}" '
                f'width="{bar_width}" '
                f'height="{bar_height}" rx="6"/>'
                '</clipPath>'
                '</defs>'
            )

            content.append(
                '<g clip-path="url(#language-bar)">'
            )

            cursor = float(bar_x)

            total_bytes = sum(
                language.bytes_count
                for language in languages
            )

            for index, language in enumerate(languages):

                if total_bytes <= 0:
                    segment_width = 0.0

                elif index == len(languages) - 1:
                    segment_width = (
                        bar_x + bar_width - cursor
                    )

                else:
                    segment_width = (
                        language.bytes_count
                        / total_bytes
                        * bar_width
                    )

                content.append(

                    self.rectangle(
                        cursor,
                        bar_y,
                        segment_width,
                        bar_height,
                        language.color,
                    )
                )

                cursor += segment_width

            content.append("</g>")

            # Two-column language legend.

            for index, language in enumerate(languages):

                column = index % 2
                row = index // 2

                column_width = (
                    width - PADDING * 2
                ) / 2

                x = PADDING + column * column_width

                y = 136 + row * 34

                content.extend([

                    self.circle(
                        x + 6,
                        y - 4,
                        5,
                        language.color,
                    ),

                    self.text(
                        x + 18,
                        y,
                        (
                            language.name
                            if len(language.name) <= 18
                            else language.name[:15] + "..."
                        ),
                        size=12,
                        weight=500,
                    ),

                    self.text(
                        x + column_width - 12,
                        y,
                        language.formatted_percentage,
                        size=12,
                        color=self.theme.muted,
                        weight=600,
                        anchor="end",
                    ),
                ])

            content.append(

                self.text(
                    PADDING,
                    height - 66,
                    "Language share is not a proficiency score.",
                    size=10,
                    color=self.theme.muted,
                )
            )

        content.append(self.repository_coverage_note(snapshot, height - 47))

        content.extend(
            self.footer(width, height, snapshot)
        )

        return self.document(
            width=width,
            height=height,
            title=f"{snapshot.user.username} Top Languages",
            description=(
                "Language distribution based on "
                "included public repository code bytes. "
                + snapshot.repository_coverage_summary
            ),
            content=content,
        )

    # =====================================================
    # 13. Streak Metric
    # =====================================================

    def streak_metric(
        self,
        x: float,
        value: int | None,
        label: str,
        description: str,
        highlight: bool = False,
    ) -> list[str]:

        content = []

        if highlight:

            content.append(

                self.circle(
                    x,
                    118,
                    34,
                    self.theme.surface,
                )
            )

        content.extend([

            self.text(
                x,
                128,
                self.format_number(value),
                size=30,
                color=self.theme.highlight,
                weight=700,
                anchor="middle",
            ),

            self.text(
                x,
                154,
                label,
                size=14,
                weight=600,
                anchor="middle",
            ),

            self.text(
                x,
                169,
                description,
                size=10,
                color=self.theme.muted,
                anchor="middle",
            ),
        ])

        return content

    # =====================================================
    # 14. Contribution Streak Card
    # =====================================================

    def render_streak(
        self,
        snapshot: StatisticsSnapshot,
    ) -> str:

        width = WIDE_CARD_WIDTH
        height = STREAK_HEIGHT

        streak = snapshot.streak
        history = snapshot.contribution_history
        start = snapshot.contribution_start_date
        end = snapshot.contribution_end_date

        subtitle = (
            f"{'Historical period' if history is not None else 'Contribution window'}: "
            f"{start} to {end}"
            if start is not None and end is not None
            else "Contribution data unavailable"
        )

        content = self.header(
            title="Contribution Streak",
            subtitle=subtitle,
            icon_name="flame",
            width=width,
        )

        column_width = width / 3

        metrics = (

            (
                streak.total_contributions
                if streak else None,

                "Total Contributions",

                "Across historical period" if history is not None else "Within displayed period",
            ),

            (
                streak.current_streak
                if streak else None,

                "Current Streak",

                self.format_date_range(
                    streak.current_streak_start,
                    streak.current_streak_end,
                ) if streak else "Data unavailable",
            ),

            (
                streak.longest_streak
                if streak else None,

                "Longest Streak",

                self.format_date_range(
                    streak.longest_streak_start,
                    streak.longest_streak_end,
                ) if streak else "Data unavailable",
            ),
        )

        for index, metric in enumerate(metrics):

            value, label, description = metric

            x = column_width * (index + 0.5)

            content.extend(

                self.streak_metric(
                    x=x,
                    value=value,
                    label=label,
                    description=description,
                    highlight=index == 1,
                )
            )

        for index in (1, 2):

            x = column_width * index

            content.append(

                self.line(
                    x,
                    88,
                    x,
                    160,
                )
            )

        content.extend(
            self.footer(width, height, snapshot)
        )

        return self.document(
            width=width,
            height=height,
            title=f"{snapshot.user.username} Contribution Streak",
            description=(
                "Current and longest GitHub-visible contribution streaks "
                f"within {start} to {end}."
                if start is not None and end is not None
                else "Contribution data unavailable."
            ),
            content=content,
        )

    # =====================================================
    # 15. Contribution Heatmap
    # =====================================================

    def render_activity(
        self,
        snapshot: StatisticsSnapshot,
    ) -> str:

        width = WIDE_CARD_WIDTH
        height = ACTIVITY_HEIGHT

        calendar = snapshot.calendar

        subtitle = (

            f"{calendar.total_contributions:,} contributions "
            f"across {calendar.active_days} active days"
            f" | {calendar.start_date} to {calendar.end_date}"

            if calendar is not None

            else "Contribution data unavailable"
        )

        content = self.header(
            title="Contribution Activity",
            subtitle=subtitle,
            icon_name="calendar",
            width=width,
        )

        if calendar is None or not calendar.days:

            content.append(

                self.text(
                    width / 2,
                    145,
                    "Contribution calendar unavailable",
                    size=16,
                    color=self.theme.muted,
                    anchor="middle",
                )
            )

        else:

            cell_size = 12
            cell_gap = 4
            cell_step = cell_size + cell_gap

            grid_x = 72
            grid_y = 101

            first_day = calendar.start_date

            sunday_offset = (
                first_day.weekday() + 1
            ) % 7

            grid_start = first_day - timedelta(
                days=sunday_offset
            )

            # Weekday labels.

            weekday_labels = {

                1: "Mon",
                3: "Wed",
                5: "Fri",
            }

            for weekday, label in weekday_labels.items():

                content.append(

                    self.text(
                        grid_x - 12,
                        grid_y + weekday * cell_step + 10,
                        label,
                        size=10,
                        color=self.theme.muted,
                        anchor="end",
                    )
                )

            # Contribution cells and month labels.

            last_month_column = -100

            for day in calendar.days:

                offset = (
                    day.contribution_date - grid_start
                ).days

                column = offset // 7
                row = offset % 7

                x = grid_x + column * cell_step
                y = grid_y + row * cell_step

                color = get_contribution_color(
                    self.theme,
                    day.level,
                )

                tooltip = (
                    f"{day.contribution_date.isoformat()}: "
                    f"{day.count} contributions"
                )

                content.append(

                    f'<rect x="{x}" y="{y}" '
                    f'width="{cell_size}" '
                    f'height="{cell_size}" '
                    f'rx="2" fill="{color}">'
                    f'<title>{self.safe(tooltip)}</title>'
                    f'</rect>'
                )

                is_month_start = (
                    day.contribution_date.day == 1
                    or day.contribution_date == first_day
                )

                if (
                    is_month_start
                    and column - last_month_column >= 3
                ):

                    content.append(

                        self.text(
                            x,
                            grid_y - 9,
                            day.contribution_date.strftime("%b"),
                            size=10,
                            color=self.theme.muted,
                        )
                    )

                    last_month_column = column

            # Heatmap legend.

            legend_x = width - 205
            legend_y = 218

            content.append(

                self.text(
                    legend_x - 8,
                    legend_y + 9,
                    "Less",
                    size=9,
                    color=self.theme.muted,
                    anchor="end",
                )
            )

            for level in range(5):

                content.append(

                    self.rectangle(
                        legend_x + level * 15,
                        legend_y,
                        11,
                        11,
                        get_contribution_color(
                            self.theme,
                            level,
                        ),
                        radius=2,
                    )
                )

            content.append(

                self.text(
                    legend_x + 79,
                    legend_y + 9,
                    "More",
                    size=9,
                    color=self.theme.muted,
                )
            )

        content.extend(
            self.footer(width, height, snapshot)
        )

        return self.document(
            width=width,
            height=height,
            title=f"{snapshot.user.username} Contribution Activity",
            description=(
                f"Daily contribution activity from {calendar.start_date} "
                f"to {calendar.end_date}; recent display period only."
                if calendar is not None
                else "Contribution calendar unavailable."
            ),
            content=content,
        )

    # =====================================================
    # 16. Render All Statistics
    # =====================================================

    def render_all(
        self,
        snapshot: StatisticsSnapshot,
    ) -> dict[str, str]:

        theme = self.theme.name

        assets = {

            f"github-stats-{theme}.svg":
                self.render_github_stats(snapshot),

            f"top-languages-{theme}.svg":
                self.render_top_languages(snapshot),

            f"streak-{theme}.svg":
                self.render_streak(snapshot),

            f"activity-{theme}.svg":
                self.render_activity(snapshot),
        }

        for svg in assets.values():

            self.validate(svg)

        return assets
