
"""
Statistics Engine Theme System.

Responsibilities:
- Dark mode
- Light mode
- Engineering brand identity
- Contribution heatmap palettes
- Programming language colors
"""

from dataclasses import dataclass


# =========================================================
# 01. Theme Model
# =========================================================

@dataclass(frozen=True)
class Theme:

    name: str

    background: str

    surface: str

    border: str

    accent: str

    highlight: str

    text: str

    muted: str

    heading: str

    divider: str

    track: str

    shadow: str

    contribution_colors: tuple[
        str, str, str, str, str
    ]

    font_family: str = (
        "Segoe UI, Arial, sans-serif"
    )

    border_radius: int = 12


# =========================================================
# 02. Dark Theme
# =========================================================

DARK_THEME = Theme(

    name="dark",

    background="#0D1117",

    surface="#161B22",

    border="#065F46",

    accent="#00A86B",

    highlight="#34D399",

    text="#ECFDF5",

    muted="#8B949E",

    heading="#34D399",

    divider="#30363D",

    track="#21262D",

    shadow="#000000",

    contribution_colors=(

        "#161B22",

        "#0E4429",

        "#006D32",

        "#26A641",

        "#39D353",
    ),
)


# =========================================================
# 03. Light Theme
# =========================================================

LIGHT_THEME = Theme(

    name="light",

    background="#FFFFFF",

    surface="#F0FDF4",

    border="#A7F3D0",

    accent="#047857",

    highlight="#059669",

    text="#0F172A",

    muted="#64748B",

    heading="#047857",

    divider="#D1D5DB",

    track="#E5E7EB",

    shadow="#CBD5E1",

    contribution_colors=(

        "#EBEDF0",

        "#9BE9A8",

        "#40C463",

        "#30A14E",

        "#216E39",
    ),
)


# =========================================================
# 04. Theme Registry
# =========================================================

THEMES: dict[str, Theme] = {

    "dark": DARK_THEME,

    "light": LIGHT_THEME,
}


# =========================================================
# 05. Programming Language Colors
# =========================================================

LANGUAGE_COLORS: dict[str, str] = {

    # Backend Languages

    "C#": "#178600",

    "Java": "#B07219",

    "Python": "#3572A5",

    "Go": "#00ADD8",

    "Rust": "#DEA584",

    "PHP": "#4F5D95",

    "C": "#555555",

    "C++": "#F34B7D",

    # Frontend Languages

    "TypeScript": "#3178C6",

    "JavaScript": "#F1E05A",

    "HTML": "#E34C26",

    "CSS": "#563D7C",

    "SCSS": "#C6538C",

    "Sass": "#A53B70",

    "Vue": "#41B883",

    # Mobile Languages

    "Dart": "#00B4AB",

    "Kotlin": "#A97BFF",

    "Swift": "#F05138",

    # Database Languages

    "SQL": "#E38C00",

    "TSQL": "#E38C00",

    "PLpgSQL": "#336790",

    # DevOps & Automation

    "PowerShell": "#012456",

    "Shell": "#89E051",

    "Dockerfile": "#384D54",

    "HCL": "#844FBA",

    "Makefile": "#427819",

    "Batchfile": "#C1F12E",

    # Configuration & Documentation

    "YAML": "#CB171E",

    "JSON": "#292929",

    "XML": "#0060AC",

    "Markdown": "#083FA1",

    "Jupyter Notebook": "#DA5B0B",

    # Other

    "Other": "#8B949E",
}


DEFAULT_LANGUAGE_COLOR = "#8B949E"


# =========================================================
# 06. Theme Helpers
# =========================================================

def get_theme(name: str) -> Theme:
    """Return a registered theme."""

    normalized_name = name.strip().lower()

    if normalized_name not in THEMES:

        raise ValueError(
            f"Unsupported theme: {name}"
        )

    return THEMES[normalized_name]


def get_language_color(language: str) -> str:
    """Return a programming language color."""

    return LANGUAGE_COLORS.get(
        language,
        DEFAULT_LANGUAGE_COLOR,
    )


def get_contribution_color(
    theme: Theme,
    level: int,
) -> str:
    """Return a contribution heatmap color."""

    normalized_level = max(
        0,
        min(level, 4),
    )

    return theme.contribution_colors[
        normalized_level
    ]
