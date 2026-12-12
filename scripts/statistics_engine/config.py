
"""
Statistics Engine Configuration.

Responsibilities:
- Project paths
- GitHub account configuration
- API settings
- Authentication
- Statistics preferences
- Output file configuration
"""

from dataclasses import dataclass, field
from pathlib import Path
import os


# =========================================================
# 01. Project Paths
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ASSETS_DIRECTORY = PROJECT_ROOT / "assets"

STATISTICS_DIRECTORY = ASSETS_DIRECTORY / "statistics"


# =========================================================
# 02. GitHub Configuration
# =========================================================

DEFAULT_USERNAME = "MinaNasser"

GITHUB_API_URL = "https://api.github.com"

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"

GITHUB_API_VERSION = "2022-11-28"

USER_AGENT = "My-Engineering-Journey-Statistics/1.0"


# =========================================================
# 03. API Configuration
# =========================================================

REQUEST_TIMEOUT = 30

MAX_RETRIES = 3

RETRY_DELAY = 2

PAGE_SIZE = 100


# =========================================================
# 04. Statistics Preferences
# =========================================================

CONTRIBUTION_DAYS = 365

MAX_LANGUAGES = 6

EXCLUDE_FORKS = True

EXCLUDE_PRIVATE_REPOSITORIES = True

EXCLUDE_ARCHIVED_REPOSITORIES = False


# =========================================================
# 05. Output Configuration
# =========================================================

SUPPORTED_THEMES = (
    "dark",
    "light",
)

STATISTICS_ASSETS = (
    "github-stats",
    "top-languages",
    "streak",
    "activity",
)

EXPECTED_SVG_COUNT = (
    len(SUPPORTED_THEMES) * len(STATISTICS_ASSETS)
)


# =========================================================
# 06. Application Settings
# =========================================================

@dataclass(frozen=True)
class Settings:

    username: str = field(
        default_factory=lambda: (
            os.getenv("GITHUB_USERNAME")
            or DEFAULT_USERNAME
        ).strip()
    )

    token: str = field(
        default_factory=lambda: (
            os.getenv("STATISTICS_TOKEN")
            or os.getenv("GITHUB_TOKEN")
            or ""
        ).strip(),
        repr=False,
    )

    output_directory: Path = STATISTICS_DIRECTORY

    api_url: str = GITHUB_API_URL

    graphql_url: str = GITHUB_GRAPHQL_URL

    api_version: str = GITHUB_API_VERSION

    request_timeout: int = REQUEST_TIMEOUT

    max_retries: int = MAX_RETRIES

    retry_delay: int = RETRY_DELAY

    page_size: int = PAGE_SIZE

    contribution_days: int = CONTRIBUTION_DAYS

    max_languages: int = MAX_LANGUAGES

    exclude_forks: bool = EXCLUDE_FORKS

    exclude_private_repositories: bool = (
        EXCLUDE_PRIVATE_REPOSITORIES
    )

    exclude_archived_repositories: bool = (
        EXCLUDE_ARCHIVED_REPOSITORIES
    )

    themes: tuple[str, ...] = SUPPORTED_THEMES

    @property
    def is_authenticated(self) -> bool:
        """Return whether an API token is available."""

        return bool(self.token)

    def validate(self) -> None:
        """Validate application settings."""

        if not self.username:
            raise ValueError(
                "GitHub username is required."
            )

        if self.request_timeout <= 0:
            raise ValueError(
                "Request timeout must be positive."
            )

        if self.max_retries < 0:
            raise ValueError(
                "Maximum retries cannot be negative."
            )

        if not 1 <= self.page_size <= 100:
            raise ValueError(
                "Page size must be between 1 and 100."
            )

        if self.retry_delay < 0:
            raise ValueError(
                "Retry delay cannot be negative."
            )

        if not 1 <= self.contribution_days <= 365:
            raise ValueError(
                "Contribution days must be between 1 and 365."
            )

        if self.max_languages <= 0:
            raise ValueError(
                "Maximum languages must be positive."
            )

        if not self.themes:
            raise ValueError(
                "At least one theme is required."
            )

        if len(set(self.themes)) != len(self.themes):
            raise ValueError(
                "Duplicate themes are not allowed."
            )

        for theme in self.themes:

            if theme not in SUPPORTED_THEMES:
                raise ValueError(
                    f"Unsupported theme: {theme}"
                )

    def ensure_directories(self) -> None:
        """Create required output directories."""

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True,
        )


# =========================================================
# 07. Settings Factory
# =========================================================

def get_settings() -> Settings:
    """Create and validate application settings."""

    settings = Settings()

    settings.validate()

    return settings
