"""
Statistics Engine Configuration.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.0.2

Responsibilities:
- Project paths
- GitHub account configuration
- API settings
- Authentication
- Request throttling
- Retry and rate limit policies
- Statistics preferences
- Repository exclusion policy
- Repository access configuration
- Output file configuration
- Centralized configuration validation
"""

from __future__ import annotations

import math
import os
import re

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType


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

USER_AGENT = "My-Engineering-Journey-Statistics/1.0.2"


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
# 06. Repository Exclusion Policy
# =========================================================
#
# Explicitly excluded repositories.
#
# Format:
#
#     "owner/repository": "reason"
#
# Repository matching is case-insensitive.
#
# Exclusions must be explicitly configured.
#
# Unknown permission errors must not result in automatic
# repository exclusion.
#
# Repository exclusions apply to repository-based
# statistics, not GitHub's account-wide contribution
# statistics.
#
# =========================================================

EXCLUDED_REPOSITORIES: Mapping[str, str] = (
    MappingProxyType(
        {
            # ---------------------------------------------
            # GitHub Repository Access Block
            #
            # Repository: MinaNasser/Netflix-colon
            # HTTP Status: 403 Forbidden
            # Reason: Trademark
            # Blocked Since: 2025-06-26T13:29:15Z
            #
            # Confirmed through GitHub REST API.
            # ---------------------------------------------

            "MinaNasser/Netflix-colon": "trademark",
        }
    )
)


# ---------------------------------------------------------
# Repository Name Validation
# ---------------------------------------------------------

REPOSITORY_FULL_NAME_PATTERN = re.compile(
    r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$"
)


# =========================================================
# 07. Output Configuration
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
# 08. Application Settings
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

    # -----------------------------------------------------
    # Repository Exclusion Configuration
    # -----------------------------------------------------

    excluded_repositories: Mapping[str, str] = field(
        default_factory=lambda: EXCLUDED_REPOSITORIES,
        hash=False,
    )

    # -----------------------------------------------------
    # Internal Repository Exclusion Lookup
    # -----------------------------------------------------

    _repository_exclusion_lookup: Mapping[str, str] = field(
        init=False,
        repr=False,
        compare=False,
        hash=False,
    )

    # =====================================================
    # 09. Settings Initialization
    # =====================================================

    def __post_init__(self) -> None:
        """
        Initialize immutable repository exclusion settings.

        A defensive copy prevents external dictionaries
        from modifying the active exclusion policy after
        settings initialization.
        """

        if not isinstance(
            self.excluded_repositories,
            Mapping,
        ):

            raise ValueError(
                "Excluded repositories must be "
                "a mapping of repository names to reasons."
            )

        exclusions = dict(
            self.excluded_repositories
        )

        object.__setattr__(
            self,
            "excluded_repositories",
            MappingProxyType(exclusions),
        )

        self._validate_repository_exclusion_settings()

        normalized_exclusions = {

            self.normalize_repository_name(full_name): (
                reason.strip()
            )

            for full_name, reason in exclusions.items()
        }

        object.__setattr__(
            self,
            "_repository_exclusion_lookup",
            MappingProxyType(
                normalized_exclusions
            ),
        )

    # =====================================================
    # 10. Authentication
    # =====================================================

    @property
    def is_authenticated(self) -> bool:
        """Return whether an API token is available."""

        return bool(self.token)

    # =====================================================
    # 11. Repository Name Normalization
    # =====================================================

    @staticmethod
    def normalize_repository_name(
        full_name: str,
    ) -> str:
        """
        Normalize a repository name for case-insensitive
        comparison.

        Example:
            MinaNasser/Netflix-colon
            -> minanasser/netflix-colon
        """

        if not isinstance(full_name, str):

            raise ValueError(
                "Repository full name must be a string."
            )

        return full_name.strip().casefold()

    # =====================================================
    # 12. Repository Exclusion Lookup
    # =====================================================

    def get_repository_exclusion_reason(
        self,
        full_name: str,
    ) -> str | None:
        """
        Return the configured exclusion reason.

        Returns None when the repository is not explicitly
        excluded.
        """

        normalized_name = (
            self.normalize_repository_name(
                full_name
            )
        )

        return self._repository_exclusion_lookup.get(
            normalized_name
        )

    def is_repository_excluded(
        self,
        full_name: str,
    ) -> bool:
        """
        Determine whether a repository is explicitly
        excluded from repository-based statistics.
        """

        return (
            self.get_repository_exclusion_reason(
                full_name
            )
            is not None
        )

    @property
    def excluded_repository_count(self) -> int:
        """
        Return the number of configured exclusions.

        This represents configured exclusions, not the
        number of exclusions actually matched during a
        generation run.
        """

        return len(
            self._repository_exclusion_lookup
        )

    @property
    def has_repository_exclusions(self) -> bool:
        """Return whether repository exclusions exist."""

        return self.excluded_repository_count > 0

    # =====================================================
    # 13. Settings Validation
    # =====================================================

    def validate(self) -> None:
        """Validate application settings."""

        self._validate_account()

        self._validate_api_settings()

        self._validate_retry_settings()

        self._validate_statistics_settings()

        self._validate_repository_exclusion_settings()

        self._validate_rendering_settings()

    # =====================================================
    # 14. Account Validation
    # =====================================================

    def _validate_account(self) -> None:

        if not self.username.strip():

            raise ValueError(
                "GitHub username is required."
            )

    # =====================================================
    # 15. API Settings Validation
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
    # 16. Retry Settings Validation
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
    # 17. Statistics Settings Validation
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
    # 18. Repository Exclusion Settings Validation
    # =====================================================

    def _validate_repository_exclusion_settings(
        self,
    ) -> None:
        """
        Validate the explicit repository exclusion policy.

        Validation rules:
        - Configuration must be a mapping.
        - Repository names must use owner/repository format.
        - Repository names must not contain whitespace.
        - Exclusion reasons must be non-empty strings.
        - Exclusion reasons must not contain control
          characters.
        - Duplicate case-insensitive names are rejected.
        """

        if not isinstance(
            self.excluded_repositories,
            Mapping,
        ):

            raise ValueError(
                "Excluded repositories must be "
                "a mapping."
            )

        normalized_names: set[str] = set()

        for full_name, reason in (
            self.excluded_repositories.items()
        ):

            # ---------------------------------------------
            # Validate Repository Name Type
            # ---------------------------------------------

            if not isinstance(full_name, str):

                raise ValueError(
                    "Excluded repository names "
                    "must be strings."
                )

            # ---------------------------------------------
            # Validate Repository Name Whitespace
            # ---------------------------------------------

            if full_name != full_name.strip():

                raise ValueError(
                    "Excluded repository names must not "
                    "contain leading or trailing whitespace."
                )

            # ---------------------------------------------
            # Validate Repository Full Name
            # ---------------------------------------------

            if not REPOSITORY_FULL_NAME_PATTERN.fullmatch(
                full_name
            ):

                raise ValueError(
                    "Excluded repository names must "
                    "use owner/repository format."
                )

            # ---------------------------------------------
            # Validate Repository Path Components
            # ---------------------------------------------

            owner, repository = full_name.split(
                "/",
                maxsplit=1,
            )

            if (
                not owner
                or owner.startswith("-")
                or owner.endswith("-")
                or "--" in owner
            ):

                raise ValueError(
                    "Excluded repository owner "
                    "contains an invalid name."
                )

            if repository in {".", ".."}:

                raise ValueError(
                    "Excluded repository contains "
                    "an invalid repository name."
                )

            # ---------------------------------------------
            # Validate Exclusion Reason
            # ---------------------------------------------

            if (
                not isinstance(reason, str)
                or not reason.strip()
            ):

                raise ValueError(
                    "Every excluded repository must "
                    "have a non-empty exclusion reason."
                )

            # ---------------------------------------------
            # Prevent Control Characters in Reasons
            # ---------------------------------------------

            if any(
                ord(character) < 32
                or 127 <= ord(character) <= 159
                for character in reason
            ):

                raise ValueError(
                    "Repository exclusion reasons must "
                    "not contain control characters."
                )

            # ---------------------------------------------
            # Detect Case-Insensitive Duplicates
            # ---------------------------------------------

            normalized_name = (
                self.normalize_repository_name(
                    full_name
                )
            )

            if normalized_name in normalized_names:

                raise ValueError(
                    "Duplicate excluded repository: "
                    f"{full_name}"
                )

            normalized_names.add(
                normalized_name
            )

    # =====================================================
    # 19. Rendering Settings Validation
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
    # 20. Directory Management
    # =====================================================

    def ensure_directories(self) -> None:
        """Create required output directories."""

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True,
        )


# =========================================================
# 21. Settings Factory
# =========================================================

def get_settings() -> Settings:
    """Create and validate application settings."""

    settings = Settings()

    settings.validate()

    return settings