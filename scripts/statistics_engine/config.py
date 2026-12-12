"""
Statistics Engine Configuration.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0

Responsibilities:
- Project paths
- GitHub account configuration
- API settings
- Authentication
- Request throttling
- Retry and rate limit policies
- Statistics preferences
- Historical contribution configuration
- Account creation date resolution
- Custom contribution start date support
- Contribution query window configuration
- Contribution calendar display configuration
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
from datetime import date, datetime, timezone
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

USER_AGENT = "My-Engineering-Journey-Statistics/1.1.0"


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

# ---------------------------------------------------------
# Historical Contribution Modes
# ---------------------------------------------------------

CONTRIBUTION_MODE_ACCOUNT_CREATION = "account_creation"

CONTRIBUTION_MODE_CUSTOM_DATE = "custom_date"

SUPPORTED_CONTRIBUTION_MODES = (
    CONTRIBUTION_MODE_ACCOUNT_CREATION,
    CONTRIBUTION_MODE_CUSTOM_DATE,
)


# ---------------------------------------------------------
# Historical Contribution Configuration
# ---------------------------------------------------------
#
# Supported modes:
#
# account_creation:
#     Retrieve contribution history from the actual
#     GitHub account creation date.
#
# custom_date:
#     Retrieve contribution history from an explicitly
#     configured date using YYYY-MM-DD format.
#
# Default:
#     Account creation date is resolved dynamically
#     through the GitHub REST API.
#
# =========================================================

CONTRIBUTION_MODE = CONTRIBUTION_MODE_ACCOUNT_CREATION

CONTRIBUTION_START_DATE: str | None = None


# ---------------------------------------------------------
# Historical Contribution Query Configuration
# ---------------------------------------------------------
#
# Historical contribution retrieval is divided into
# multiple non-overlapping GraphQL query windows.
#
# This setting limits the duration of each individual
# query, not the complete contribution history.
#
# =========================================================

CONTRIBUTION_QUERY_MAX_DAYS = 365


# ---------------------------------------------------------
# Contribution Calendar Display Configuration
# ---------------------------------------------------------
#
# Controls the number of days displayed in the
# contribution activity heatmap.
#
# This setting does not limit historical contribution
# totals or historical streak calculations.
#
# =========================================================

CONTRIBUTION_DAYS = 365


# ---------------------------------------------------------
# Language Statistics
# ---------------------------------------------------------

MAX_LANGUAGES = 6


# ---------------------------------------------------------
# Repository Filtering
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# Contribution Date Validation
# ---------------------------------------------------------

CONTRIBUTION_DATE_PATTERN = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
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
    # Historical Contribution Configuration
    # -----------------------------------------------------

    contribution_mode: str = CONTRIBUTION_MODE

    contribution_start_date: str | None = (
        CONTRIBUTION_START_DATE
    )

    contribution_query_max_days: int = (
        CONTRIBUTION_QUERY_MAX_DAYS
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
    # 13. Historical Contribution Mode
    # =====================================================

    @property
    def uses_account_creation_date(self) -> bool:
        """
        Return whether historical contribution retrieval
        starts from the actual GitHub account creation date.
        """

        return (
            self.contribution_mode
            == CONTRIBUTION_MODE_ACCOUNT_CREATION
        )

    @property
    def uses_custom_contribution_date(self) -> bool:
        """
        Return whether historical contribution retrieval
        starts from an explicitly configured date.
        """

        return (
            self.contribution_mode
            == CONTRIBUTION_MODE_CUSTOM_DATE
        )

    @property
    def custom_contribution_start_date(self) -> date | None:
        """
        Return the parsed custom contribution start date.

        Returns None when no custom date is configured.
        """

        if self.contribution_start_date is None:

            return None

        return self._parse_custom_contribution_date(
            self.contribution_start_date
        )

    # =====================================================
    # 14. Contribution Date Helpers
    # =====================================================

    @staticmethod
    def _parse_custom_contribution_date(
        value: str,
    ) -> date:
        """
        Parse a custom contribution start date.

        Expected format:
            YYYY-MM-DD
        """

        if (
            not isinstance(value, str)
            or not CONTRIBUTION_DATE_PATTERN.fullmatch(value)
        ):

            raise ValueError(
                "Contribution start date must use "
                "YYYY-MM-DD format."
            )

        try:

            return date.fromisoformat(value)

        except ValueError:

            raise ValueError(
                "Invalid contribution start date."
            ) from None

    @staticmethod
    def parse_account_creation_date(
        account_created_at: str,
    ) -> date:
        """
        Parse the GitHub account creation timestamp.

        GitHub REST API returns an ISO 8601 timestamp
        containing timezone information.

        Example:
            2019-04-17T10:30:00Z

        The returned date is normalized to UTC.
        """

        if (
            not isinstance(account_created_at, str)
            or not account_created_at.strip()
        ):

            raise ValueError(
                "GitHub account creation timestamp "
                "is required."
            )

        try:

            created_at = datetime.fromisoformat(
                account_created_at.replace(
                    "Z",
                    "+00:00",
                )
            )

        except ValueError:

            raise ValueError(
                "Invalid GitHub account creation timestamp."
            ) from None

        if (
            created_at.tzinfo is None
            or created_at.utcoffset() is None
        ):

            raise ValueError(
                "GitHub account creation timestamp must "
                "include timezone information."
            )

        return created_at.astimezone(
            timezone.utc
        ).date()

    # =====================================================
    # 15. Historical Contribution Start Date Resolution
    # =====================================================

    def resolve_contribution_start_date(
        self,
        account_created_at: str,
    ) -> date:
        """
        Resolve the effective historical contribution
        start date.

        Account creation mode:
            Use the actual GitHub account creation date.

        Custom date mode:
            Use the explicitly configured start date.

        Validation:
        - Account creation must be a valid UTC date.
        - Account creation cannot be in the future.
        - Custom start date cannot precede account creation.
        - Custom start date cannot be in the future.

        No account creation date is hardcoded.
        """

        self._validate_contribution_settings()

        account_start = (
            self.parse_account_creation_date(
                account_created_at
            )
        )

        today = datetime.now(
            timezone.utc
        ).date()

        if account_start > today:

            raise ValueError(
                "GitHub account creation date cannot "
                "be in the future."
            )

        # -------------------------------------------------
        # Account Creation Mode
        # -------------------------------------------------

        if self.uses_account_creation_date:

            return account_start

        # -------------------------------------------------
        # Custom Date Mode
        # -------------------------------------------------

        custom_start = (
            self.custom_contribution_start_date
        )

        if custom_start is None:

            raise ValueError(
                "Custom contribution start date is required."
            )

        if custom_start < account_start:

            raise ValueError(
                "Contribution start date cannot precede "
                "GitHub account creation."
            )

        if custom_start > today:

            raise ValueError(
                "Contribution start date cannot "
                "be in the future."
            )

        return custom_start

    # =====================================================
    # 16. Settings Validation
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
    # 17. Account Validation
    # =====================================================

    def _validate_account(self) -> None:

        if not self.username.strip():

            raise ValueError(
                "GitHub username is required."
            )

    # =====================================================
    # 18. API Settings Validation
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
    # 19. Retry Settings Validation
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
    # 20. Statistics Settings Validation
    # =====================================================

    def _validate_statistics_settings(self) -> None:

        self._validate_contribution_settings()

        if (
            not isinstance(self.max_languages, int)
            or isinstance(self.max_languages, bool)
            or self.max_languages <= 0
        ):

            raise ValueError(
                "Maximum languages must be "
                "a positive integer."
            )

    # =====================================================
    # 21. Historical Contribution Settings Validation
    # =====================================================

    def _validate_contribution_settings(self) -> None:
        """
        Validate historical contribution configuration.

        Validation rules:
        - Contribution mode must be supported.
        - GraphQL query windows must contain 1 to 365 days.
        - Display calendar must contain 1 to 365 days.
        - Account creation mode must not define a custom date.
        - Custom date mode requires a valid start date.
        - Custom start date cannot be in the future.
        """

        # -------------------------------------------------
        # Contribution Mode
        # -------------------------------------------------

        if (
            not isinstance(self.contribution_mode, str)
            or self.contribution_mode
            not in SUPPORTED_CONTRIBUTION_MODES
        ):

            raise ValueError(
                "Unsupported contribution mode."
            )

        # -------------------------------------------------
        # GraphQL Query Window
        # -------------------------------------------------

        if (
            not isinstance(
                self.contribution_query_max_days,
                int,
            )
            or isinstance(
                self.contribution_query_max_days,
                bool,
            )
            or not (
                1 <= self.contribution_query_max_days <= 365
            )
        ):

            raise ValueError(
                "Contribution query window must be "
                "between 1 and 365 days."
            )

        # -------------------------------------------------
        # Contribution Calendar Display Window
        # -------------------------------------------------

        if (
            not isinstance(self.contribution_days, int)
            or isinstance(self.contribution_days, bool)
            or not 1 <= self.contribution_days <= 365
        ):

            raise ValueError(
                "Contribution calendar days must be "
                "between 1 and 365."
            )

        # -------------------------------------------------
        # Account Creation Mode
        # -------------------------------------------------

        if self.uses_account_creation_date:

            if self.contribution_start_date is not None:

                raise ValueError(
                    "A custom contribution start date "
                    "must not be configured when using "
                    "account creation mode."
                )

            return

        # -------------------------------------------------
        # Custom Date Mode
        # -------------------------------------------------

        if (
            not isinstance(
                self.contribution_start_date,
                str,
            )
            or not self.contribution_start_date.strip()
        ):

            raise ValueError(
                "Custom contribution mode requires "
                "a start date."
            )

        start_date = (
            self._parse_custom_contribution_date(
                self.contribution_start_date
            )
        )

        today = datetime.now(
            timezone.utc
        ).date()

        if start_date > today:

            raise ValueError(
                "Contribution start date cannot "
                "be in the future."
            )

    # =====================================================
    # 22. Repository Exclusion Settings Validation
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
    # 23. Rendering Settings Validation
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
    # 24. Directory Management
    # =====================================================

    def ensure_directories(self) -> None:
        """Create required output directories."""

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True,
        )


# =========================================================
# 25. Settings Factory
# =========================================================

def get_settings() -> Settings:
    """Create and validate application settings."""

    settings = Settings()

    settings.validate()

    return settings