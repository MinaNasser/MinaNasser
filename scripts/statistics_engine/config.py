"""
Statistics Engine Configuration.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy

Responsibilities:
- Project paths
- GitHub account configuration
- API settings
- Authentication
- Request throttling
- Retry and rate limit policies
- Statistics preferences
- Output file configuration
- Centralized configuration validation
"""

from __future__ import annotations

import math
import os

from dataclasses import dataclass, field
from pathlib import Path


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

USER_AGENT = "My-Engineering-Journey-Statistics/1.0.1"


# =========================================================
# 03. API Configuration
# =========================================================

REQUEST_TIMEOUT = 30

PAGE_SIZE = 100

REQUEST_INTERVAL = 0.5


# =========================================================
# 04. Retry and Rate Limit Configuration
# =========================================================

MAX_RETRIES = 3

RETRY_DELAY = 2.0

MAX_RETRY_DELAY = 120.0

SECONDARY_RATE_LIMIT_DELAY = 60.0

RETRY_JITTER = 1.0

RATE_LIMIT_RESET_BUFFER = 2.0


# =========================================================
# 05. Statistics Preferences
# =========================================================

CONTRIBUTION_DAYS = 365

MAX_LANGUAGES = 6

EXCLUDE_FORKS = True

EXCLUDE_PRIVATE_REPOSITORIES = True

EXCLUDE_ARCHIVED_REPOSITORIES = False


# =========================================================
# 06. Output Configuration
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
    len(SUPPORTED_THEMES)
    * len(STATISTICS_ASSETS)
)


# =========================================================
# 07. Application Settings
# =========================================================

@dataclass(frozen=True)
class Settings:

    # -----------------------------------------------------
    # GitHub Account
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # Output Directory
    # -----------------------------------------------------

    output_directory: Path = STATISTICS_DIRECTORY

    # -----------------------------------------------------
    # GitHub API Configuration
    # -----------------------------------------------------

    api_url: str = GITHUB_API_URL

    graphql_url: str = GITHUB_GRAPHQL_URL

    api_version: str = GITHUB_API_VERSION

    request_timeout: int = REQUEST_TIMEOUT

    page_size: int = PAGE_SIZE

    request_interval: float = REQUEST_INTERVAL

    # -----------------------------------------------------
    # Retry Policy
    # -----------------------------------------------------

    max_retries: int = MAX_RETRIES

    retry_delay: float = RETRY_DELAY

    max_retry_delay: float = MAX_RETRY_DELAY

    secondary_rate_limit_delay: float = (
        SECONDARY_RATE_LIMIT_DELAY
    )

    retry_jitter: float = RETRY_JITTER

    rate_limit_reset_buffer: float = (
        RATE_LIMIT_RESET_BUFFER
    )

    # -----------------------------------------------------
    # Statistics Preferences
    # -----------------------------------------------------

    contribution_days: int = CONTRIBUTION_DAYS

    max_languages: int = MAX_LANGUAGES

    exclude_forks: bool = EXCLUDE_FORKS

    exclude_private_repositories: bool = (
        EXCLUDE_PRIVATE_REPOSITORIES
    )

    exclude_archived_repositories: bool = (
        EXCLUDE_ARCHIVED_REPOSITORIES
    )

    # -----------------------------------------------------
    # Rendering Configuration
    # -----------------------------------------------------

    themes: tuple[str, ...] = SUPPORTED_THEMES

    # =====================================================
    # 08. Authentication
    # =====================================================

    @property
    def is_authenticated(self) -> bool:
        """Return whether an API token is available."""

        return bool(self.token)

    # =====================================================
    # 09. Settings Validation
    # =====================================================

    def validate(self) -> None:
        """Validate application settings."""

        self._validate_account()

        self._validate_api_settings()

        self._validate_retry_settings()

        self._validate_statistics_settings()

        self._validate_rendering_settings()

    # =====================================================
    # 10. Account Validation
    # =====================================================

    def _validate_account(self) -> None:

        if not self.username.strip():

            raise ValueError(
                "GitHub username is required."
            )

    # =====================================================
    # 11. API Settings Validation
    # =====================================================

    def _validate_api_settings(self) -> None:

        if (
            not math.isfinite(self.request_timeout)
            or self.request_timeout <= 0
        ):

            raise ValueError(
                "Request timeout must be finite "
                "and positive."
            )

        if not 1 <= self.page_size <= 100:

            raise ValueError(
                "Page size must be between 1 and 100."
            )

        if (
            not math.isfinite(self.request_interval)
            or self.request_interval < 0
        ):

            raise ValueError(
                "Request interval must be finite "
                "and non-negative."
            )

    # =====================================================
    # 12. Retry Settings Validation
    # =====================================================

    def _validate_retry_settings(self) -> None:

        if (
            not isinstance(self.max_retries, int)
            or isinstance(self.max_retries, bool)
            or self.max_retries < 0
        ):

            raise ValueError(
                "Maximum retries must be a "
                "non-negative integer."
            )

        retry_settings = {

            "Retry delay": self.retry_delay,

            "Maximum retry delay": (
                self.max_retry_delay
            ),

            "Secondary rate limit delay": (
                self.secondary_rate_limit_delay
            ),

            "Retry jitter": self.retry_jitter,

            "Rate limit reset buffer": (
                self.rate_limit_reset_buffer
            ),
        }

        for name, value in retry_settings.items():

            if not math.isfinite(value) or value < 0:

                raise ValueError(
                    f"{name} must be finite "
                    "and non-negative."
                )

        if self.max_retry_delay <= 0:

            raise ValueError(
                "Maximum retry delay must be positive."
            )

        if self.retry_delay > self.max_retry_delay:

            raise ValueError(
                "Retry delay cannot exceed "
                "maximum retry delay."
            )

        if self.secondary_rate_limit_delay < 60:

            raise ValueError(
                "Secondary rate limit delay must "
                "be at least 60 seconds."
            )

        if (
            self.secondary_rate_limit_delay
            > self.max_retry_delay
        ):

            raise ValueError(
                "Secondary rate limit delay cannot "
                "exceed maximum retry delay."
            )

    # =====================================================
    # 13. Statistics Settings Validation
    # =====================================================

    def _validate_statistics_settings(self) -> None:

        if not 1 <= self.contribution_days <= 365:

            raise ValueError(
                "Contribution days must be "
                "between 1 and 365."
            )

        if self.max_languages <= 0:

            raise ValueError(
                "Maximum languages must be positive."
            )

    # =====================================================
    # 14. Rendering Settings Validation
    # =====================================================

    def _validate_rendering_settings(self) -> None:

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

    # =====================================================
    # 15. Directory Management
    # =====================================================

    def ensure_directories(self) -> None:
        """Create required output directories."""

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True,
        )


# =========================================================
# 16. Settings Factory
# =========================================================

def get_settings() -> Settings:
    """Create and validate application settings."""

    settings = Settings()

    settings.validate()

    return settings