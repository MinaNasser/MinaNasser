"""
Statistics Engine Domain Models.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.0.2

Responsibilities:
- GitHub user information
- Repository statistics
- Repository exclusion metadata
- Repository statistics coverage
- Programming language statistics
- Contribution calendar
- Contribution streak
- Aggregated statistics snapshot
- Statistics scope transparency
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone


# =========================================================
# 01. GitHub User
# =========================================================

@dataclass(frozen=True)
class GitHubUser:

    username: str

    display_name: str

    profile_url: str

    avatar_url: str

    followers: int = 0

    following: int = 0

    public_repositories: int = 0

    created_at: str = ""


# =========================================================
# 02. Repository Statistics
# =========================================================

@dataclass(frozen=True)
class RepositoryStatistics:

    name: str

    full_name: str

    stars: int = 0

    forks: int = 0

    is_private: bool = False

    is_fork: bool = False

    is_archived: bool = False

    languages: dict[str, int] = field(
        default_factory=dict
    )


# =========================================================
# 03. Repository Exclusion
# =========================================================

@dataclass(frozen=True)
class RepositoryExclusion:
    """
    Represents a repository explicitly excluded from
    repository-based statistics.

    Exclusions must be intentional and documented.
    Unexpected API failures must not be converted into
    exclusions automatically.
    """

    full_name: str

    reason: str

    # -----------------------------------------------------
    # Validation
    # -----------------------------------------------------

    def __post_init__(self) -> None:

        if (
            not isinstance(self.full_name, str)
            or not self.full_name.strip()
        ):

            raise ValueError(
                "Excluded repository full name is required."
            )

        if self.full_name != self.full_name.strip():

            raise ValueError(
                "Excluded repository full name must not "
                "contain surrounding whitespace."
            )

        parts = self.full_name.split("/")

        if (
            len(parts) != 2
            or not all(parts)
            or any(
                character.isspace()
                for character in self.full_name
            )
        ):

            raise ValueError(
                "Excluded repository must use "
                "owner/repository format."
            )

        if (
            not isinstance(self.reason, str)
            or not self.reason.strip()
        ):

            raise ValueError(
                "Repository exclusion reason is required."
            )

        if any(
            ord(character) < 32
            or 127 <= ord(character) <= 159
            for character in self.reason
        ):

            raise ValueError(
                "Repository exclusion reason must not "
                "contain control characters."
            )

        object.__setattr__(
            self,
            "reason",
            self.reason.strip(),
        )

    # -----------------------------------------------------
    # Repository Owner
    # -----------------------------------------------------

    @property
    def owner(self) -> str:

        return self.full_name.split(
            "/",
            maxsplit=1,
        )[0]

    # -----------------------------------------------------
    # Repository Name
    # -----------------------------------------------------

    @property
    def repository_name(self) -> str:

        return self.full_name.split(
            "/",
            maxsplit=1,
        )[1]

    # -----------------------------------------------------
    # Normalized Repository Name
    # -----------------------------------------------------

    @property
    def normalized_full_name(self) -> str:

        return self.full_name.casefold()


# =========================================================
# 04. Repository Coverage
# =========================================================

@dataclass(frozen=True)
class RepositoryCoverage:
    """
    Describes the coverage of repository-based statistics.

    Eligible repositories:
        Repositories that passed the standard ownership,
        visibility, fork, and archive filtering rules,
        before explicit exclusions.

    Included repositories:
        Eligible repositories successfully processed
        and included in the aggregated statistics.

    Excluded repositories:
        Eligible repositories intentionally excluded
        through the explicit repository exclusion policy.

    Coverage is based on repository counts, not source
    code size or contribution activity.
    """

    eligible_repositories: int = 0

    included_repositories: int = 0

    excluded_repositories: tuple[
        RepositoryExclusion, ...
    ] = field(
        default_factory=tuple
    )

    # =====================================================
    # Initialization and Validation
    # =====================================================

    def __post_init__(self) -> None:

        self._validate_counts()

        self._normalize_exclusions()

        self._validate_exclusions()

        self._validate_coverage()

    # -----------------------------------------------------
    # Validate Repository Counts
    # -----------------------------------------------------

    def _validate_counts(self) -> None:

        counts = {

            "Eligible repositories": (
                self.eligible_repositories
            ),

            "Included repositories": (
                self.included_repositories
            ),
        }

        for name, value in counts.items():

            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            ):

                raise ValueError(
                    f"{name} must be a "
                    "non-negative integer."
                )

        if (
            self.included_repositories
            > self.eligible_repositories
        ):

            raise ValueError(
                "Included repository count cannot "
                "exceed eligible repository count."
            )

    # -----------------------------------------------------
    # Normalize Exclusion Collection
    # -----------------------------------------------------

    def _normalize_exclusions(self) -> None:

        if not isinstance(
            self.excluded_repositories,
            (tuple, list),
        ):

            raise ValueError(
                "Excluded repositories must be "
                "a tuple or list."
            )

        object.__setattr__(
            self,
            "excluded_repositories",
            tuple(self.excluded_repositories),
        )

    # -----------------------------------------------------
    # Validate Excluded Repositories
    # -----------------------------------------------------

    def _validate_exclusions(self) -> None:

        seen: set[str] = set()

        for repository in self.excluded_repositories:

            if not isinstance(
                repository,
                RepositoryExclusion,
            ):

                raise ValueError(
                    "Excluded repositories must contain "
                    "RepositoryExclusion instances."
                )

            normalized_name = (
                repository.normalized_full_name
            )

            if normalized_name in seen:

                raise ValueError(
                    "Duplicate excluded repository: "
                    f"{repository.full_name}"
                )

            seen.add(
                normalized_name
            )

    # -----------------------------------------------------
    # Validate Repository Coverage
    # -----------------------------------------------------

    def _validate_coverage(self) -> None:

        if (
            self.excluded_repository_count
            > self.eligible_repositories
        ):

            raise ValueError(
                "Excluded repository count cannot "
                "exceed eligible repository count."
            )

        if (
            self.accounted_repository_count
            != self.eligible_repositories
        ):

            raise ValueError(
                "Incomplete repository coverage. "
                "Eligible repositories must equal "
                "included repositories plus explicitly "
                "excluded repositories."
            )

    # =====================================================
    # Coverage Properties
    # =====================================================

    # -----------------------------------------------------
    # Excluded Repository Count
    # -----------------------------------------------------

    @property
    def excluded_repository_count(self) -> int:

        return len(
            self.excluded_repositories
        )

    # -----------------------------------------------------
    # Accounted Repository Count
    # -----------------------------------------------------

    @property
    def accounted_repository_count(self) -> int:

        return (
            self.included_repositories
            + self.excluded_repository_count
        )

    # -----------------------------------------------------
    # Unaccounted Repository Count
    # -----------------------------------------------------

    @property
    def unaccounted_repository_count(self) -> int:

        return (
            self.eligible_repositories
            - self.accounted_repository_count
        )

    # -----------------------------------------------------
    # Has Repository Exclusions
    # -----------------------------------------------------

    @property
    def has_exclusions(self) -> bool:

        return (
            self.excluded_repository_count > 0
        )

    # -----------------------------------------------------
    # Has Eligible Repositories
    # -----------------------------------------------------

    @property
    def has_eligible_repositories(self) -> bool:

        return (
            self.eligible_repositories > 0
        )

    # -----------------------------------------------------
    # Has Included Repositories
    # -----------------------------------------------------

    @property
    def has_included_repositories(self) -> bool:

        return (
            self.included_repositories > 0
        )

    # -----------------------------------------------------
    # Repository Coverage Percentage
    # -----------------------------------------------------

    @property
    def coverage_percentage(self) -> float | None:
        """
        Percentage of eligible repositories included
        in the aggregated statistics.

        Returns None when no eligible repositories exist.
        """

        if not self.has_eligible_repositories:

            return None

        return (

            self.included_repositories

            / self.eligible_repositories

        ) * 100.0

    # -----------------------------------------------------
    # Repository Exclusion Percentage
    # -----------------------------------------------------

    @property
    def exclusion_percentage(self) -> float | None:

        if not self.has_eligible_repositories:

            return None

        return (

            self.excluded_repository_count

            / self.eligible_repositories

        ) * 100.0

    # -----------------------------------------------------
    # Formatted Coverage Percentage
    # -----------------------------------------------------

    @property
    def formatted_coverage_percentage(self) -> str:

        percentage = self.coverage_percentage

        if percentage is None:

            return "N/A"

        return f"{percentage:.2f}%"

    # -----------------------------------------------------
    # Formatted Exclusion Percentage
    # -----------------------------------------------------

    @property
    def formatted_exclusion_percentage(self) -> str:

        percentage = self.exclusion_percentage

        if percentage is None:

            return "N/A"

        return f"{percentage:.2f}%"

    # -----------------------------------------------------
    # Complete Accounting
    # -----------------------------------------------------

    @property
    def is_complete(self) -> bool:
        """
        Indicates whether every eligible repository
        is accounted for.

        Explicit exclusions are considered accounted for,
        but are not considered included in statistics.
        """

        return (

            self.accounted_repository_count

            == self.eligible_repositories
        )

    # -----------------------------------------------------
    # Full Repository Coverage
    # -----------------------------------------------------

    @property
    def has_full_coverage(self) -> bool:
        """
        Indicates whether all eligible repositories
        are included without explicit exclusions.
        """

        return (

            self.has_eligible_repositories

            and self.is_complete

            and not self.has_exclusions
        )

    # -----------------------------------------------------
    # Repository Coverage Label
    # -----------------------------------------------------

    @property
    def coverage_label(self) -> str:

        return (

            f"{self.included_repositories}/"

            f"{self.eligible_repositories}"

            " repositories"
        )

    # -----------------------------------------------------
    # Repository Coverage Summary
    # -----------------------------------------------------

    @property
    def summary(self) -> str:

        return (

            f"{self.included_repositories} of "

            f"{self.eligible_repositories} "

            "eligible repositories included"

            f" | {self.excluded_repository_count} excluded"

            f" | Coverage: "
            f"{self.formatted_coverage_percentage}"
        )

    # =====================================================
    # Repository Exclusion Lookup
    # =====================================================

    def get_exclusion(
        self,
        full_name: str,
    ) -> RepositoryExclusion | None:

        if not isinstance(full_name, str):

            raise ValueError(
                "Repository full name must be a string."
            )

        normalized_name = (
            full_name.strip().casefold()
        )

        for repository in self.excluded_repositories:

            if (
                repository.normalized_full_name
                == normalized_name
            ):

                return repository

        return None

    def is_repository_excluded(
        self,
        full_name: str,
    ) -> bool:

        return (

            self.get_exclusion(full_name)

            is not None
        )

    @property
    def excluded_repository_names(
        self,
    ) -> tuple[str, ...]:

        return tuple(

            repository.full_name

            for repository
            in self.excluded_repositories
        )


# =========================================================
# 05. Programming Language
# =========================================================

@dataclass(frozen=True)
class LanguageStatistics:

    name: str

    bytes_count: int

    percentage: float

    color: str

    @property
    def formatted_percentage(self) -> str:

        return f"{self.percentage:.1f}%"


# =========================================================
# 06. Daily Contribution
# =========================================================

@dataclass(frozen=True)
class ContributionDay:

    contribution_date: date

    count: int

    weekday: int

    level: int = 0


# =========================================================
# 07. Contribution Calendar
# =========================================================

@dataclass(frozen=True)
class ContributionCalendar:

    start_date: date

    end_date: date

    days: tuple[ContributionDay, ...] = field(
        default_factory=tuple
    )

    @property
    def total_contributions(self) -> int:

        return sum(
            day.count
            for day in self.days
        )

    @property
    def active_days(self) -> int:

        return sum(
            1
            for day in self.days
            if day.count > 0
        )

    @property
    def total_days(self) -> int:

        return len(self.days)

    @property
    def maximum_daily_contributions(self) -> int:

        return max(
            (day.count for day in self.days),
            default=0,
        )

    @property
    def average_daily_contributions(self) -> float:

        if not self.days:

            return 0.0

        return (
            self.total_contributions
            / len(self.days)
        )


# =========================================================
# 08. Contribution Streak
# =========================================================

@dataclass(frozen=True)
class StreakStatistics:

    total_contributions: int = 0

    current_streak: int = 0

    longest_streak: int = 0

    current_streak_start: date | None = None

    current_streak_end: date | None = None

    longest_streak_start: date | None = None

    longest_streak_end: date | None = None


# =========================================================
# 09. GitHub Statistics
# =========================================================

@dataclass(frozen=True)
class GitHubStatistics:
    """
    Aggregated GitHub statistics.

    Repository-based metrics:
    - Total stars
    - Total forks
    - Total repositories

    Contribution-based metrics:
    - Commits
    - Pull requests
    - Issues
    - Reviews
    - Contributed repositories
    - Total contributions

    Explicit repository exclusions apply only to
    repository-based aggregation.

    Contribution-based metrics retain the original
    GitHub contribution collection semantics.
    """

    total_stars: int = 0

    total_forks: int = 0

    total_commits: int | None = None

    total_pull_requests: int | None = None

    total_issues: int | None = None

    total_reviews: int | None = None

    total_repositories: int = 0

    contributed_repositories: int | None = None

    total_contributions: int | None = None


# =========================================================
# 10. Statistics Snapshot
# =========================================================

@dataclass(frozen=True)
class StatisticsSnapshot:
    """
    Represents a complete statistics generation snapshot.

    Repository coverage describes the scope of
    repository-based statistics.

    Contribution calendar and streak statistics remain
    independent of the explicit repository exclusions.
    """

    user: GitHubUser

    statistics: GitHubStatistics

    languages: tuple[LanguageStatistics, ...] = field(
        default_factory=tuple
    )

    calendar: ContributionCalendar | None = None

    streak: StreakStatistics | None = None

    generated_at: datetime = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    data_scope: str = "Public GitHub data"

    # -----------------------------------------------------
    # Repository Coverage Metadata
    # -----------------------------------------------------
    #
    # Optional for backward compatibility with existing
    # snapshots and synthetic test data.
    #
    # Production generation should explicitly provide
    # repository coverage metadata.
    #
    # -----------------------------------------------------

    repository_coverage: RepositoryCoverage | None = None

    # =====================================================
    # Snapshot Validation
    # =====================================================

    def __post_init__(self) -> None:

        if self.repository_coverage is None:

            return

        if not isinstance(
            self.repository_coverage,
            RepositoryCoverage,
        ):

            raise ValueError(
                "Repository coverage must be "
                "a RepositoryCoverage instance."
            )

        if (
            self.statistics.total_repositories
            != self.repository_coverage.included_repositories
        ):

            raise ValueError(
                "Statistics repository count does not "
                "match included repository coverage."
            )

    # =====================================================
    # Generation Metadata
    # =====================================================

    @property
    def generated_date(self) -> str:

        return self.generated_at.strftime(
            "%Y-%m-%d"
        )

    @property
    def generated_timestamp(self) -> str:

        return self.generated_at.isoformat()

    # =====================================================
    # Repository Coverage Metadata
    # =====================================================

    @property
    def has_repository_coverage(self) -> bool:

        return self.repository_coverage is not None

    @property
    def has_repository_exclusions(self) -> bool:

        if self.repository_coverage is None:

            return False

        return self.repository_coverage.has_exclusions

    @property
    def eligible_repository_count(self) -> int | None:

        if self.repository_coverage is None:

            return None

        return (
            self.repository_coverage
            .eligible_repositories
        )

    @property
    def included_repository_count(self) -> int:

        if self.repository_coverage is None:

            return self.statistics.total_repositories

        return (
            self.repository_coverage
            .included_repositories
        )

    @property
    def excluded_repository_count(self) -> int | None:

        if self.repository_coverage is None:

            return None

        return (
            self.repository_coverage
            .excluded_repository_count
        )

    @property
    def repository_coverage_percentage(
        self,
    ) -> float | None:

        if self.repository_coverage is None:

            return None

        return (
            self.repository_coverage
            .coverage_percentage
        )

    @property
    def formatted_repository_coverage(self) -> str:

        if self.repository_coverage is None:

            return "N/A"

        return (
            self.repository_coverage
            .formatted_coverage_percentage
        )

    @property
    def repository_coverage_summary(self) -> str:

        if self.repository_coverage is None:

            return (
                "Repository coverage metadata "
                "is unavailable."
            )

        return self.repository_coverage.summary

    @property
    def repository_exclusions(
        self,
    ) -> tuple[RepositoryExclusion, ...]:

        if self.repository_coverage is None:

            return ()

        return (
            self.repository_coverage
            .excluded_repositories
        )