"""
Statistics Analytics Engine.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0

Responsibilities:
- Repository eligibility filtering
- Explicit repository exclusion policy
- Repository coverage calculation
- Repository aggregation
- Language distribution
- Contribution calendar normalization
- Historical contribution aggregation
- Recent activity calendar projection
- Current streak calculation
- Longest streak calculation
- Statistics scope transparency
- Statistics snapshot creation
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .config import Settings

from .models import (
    GitHubUser,
    RepositoryStatistics,
    RepositoryExclusion,
    RepositoryCoverage,
    LanguageStatistics,
    ContributionDay,
    ContributionCalendar,
    ContributionHistory,
    StreakStatistics,
    GitHubStatistics,
    StatisticsSnapshot,
)

from .themes import get_language_color


# =========================================================
# 01. Contribution Levels
# =========================================================

CONTRIBUTION_LEVELS = {

    "NONE": 0,

    "FIRST_QUARTILE": 1,

    "SECOND_QUARTILE": 2,

    "THIRD_QUARTILE": 3,

    "FOURTH_QUARTILE": 4,
}


# =========================================================
# 02. Analytics Engine
# =========================================================

class StatisticsAnalytics:

    def __init__(
        self,
        settings: Settings,
    ) -> None:

        self.settings = settings

        self.settings.validate()

    # =====================================================
    # 03. Safe Integer Conversion
    # =====================================================

    @staticmethod
    def optional_integer(
        value: Any,
    ) -> int | None:

        if value is None:

            return None

        if isinstance(value, bool):

            return None

        try:

            return max(
                0,
                int(value),
            )

        except (
            TypeError,
            ValueError,
            OverflowError,
        ):

            return None

    # =====================================================
    # 04. Repository Eligibility Filtering
    # =====================================================

    def filter_eligible_repositories(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
    ) -> tuple[RepositoryStatistics, ...]:
        """
        Apply standard repository eligibility rules.

        Explicit repository exclusions are intentionally
        not applied at this stage.

        This preserves the eligible repository count
        required for accurate coverage calculation.
        """

        filtered: list[
            RepositoryStatistics
        ] = []

        seen: set[str] = set()

        for repository in repositories:

            # ---------------------------------------------
            # Private Repositories
            # ---------------------------------------------

            if repository.is_private:

                continue

            # ---------------------------------------------
            # Forked Repositories
            # ---------------------------------------------

            if (
                self.settings.exclude_forks
                and repository.is_fork
            ):

                continue

            # ---------------------------------------------
            # Archived Repositories
            # ---------------------------------------------

            if (
                self.settings.exclude_archived_repositories
                and repository.is_archived
            ):

                continue

            # ---------------------------------------------
            # Repository Full Name Validation
            # ---------------------------------------------

            full_name = repository.full_name

            if not isinstance(full_name, str):

                raise ValueError(
                    "Repository full name must be a string."
                )

            parts = full_name.split("/")

            if (
                len(parts) != 2
                or not all(parts)
                or any(
                    character.isspace()
                    for character in full_name
                )
            ):

                raise ValueError(
                    "Invalid repository full name."
                )

            owner = parts[0]

            # ---------------------------------------------
            # Repository Ownership
            # ---------------------------------------------

            if (
                owner.casefold()
                != self.settings.username.casefold()
            ):

                continue

            # ---------------------------------------------
            # Duplicate Repository Protection
            # ---------------------------------------------

            key = (
                self.settings.normalize_repository_name(
                    full_name
                )
            )

            if key in seen:

                continue

            filtered.append(repository)

            seen.add(key)

        return tuple(filtered)

    # =====================================================
    # 05. Explicit Repository Exclusion Policy
    # =====================================================

    def apply_repository_exclusions(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
    ) -> tuple[
        tuple[RepositoryStatistics, ...],
        RepositoryCoverage,
    ]:
        """
        Apply the explicit repository exclusion policy.

        Returns:
            Included repositories.
            Repository coverage metadata.

        Only repositories explicitly configured for
        exclusion are removed.

        Unexpected API failures are never interpreted
        as repository exclusions.
        """

        eligible_repositories = (
            self.filter_eligible_repositories(
                repositories
            )
        )

        included: list[
            RepositoryStatistics
        ] = []

        excluded: list[
            RepositoryExclusion
        ] = []

        for repository in eligible_repositories:

            reason = (
                self.settings
                .get_repository_exclusion_reason(
                    repository.full_name
                )
            )

            if reason is not None:

                excluded.append(

                    RepositoryExclusion(

                        full_name=repository.full_name,

                        reason=reason,
                    )
                )

                continue

            included.append(repository)

        coverage = RepositoryCoverage(

            eligible_repositories=len(
                eligible_repositories
            ),

            included_repositories=len(
                included
            ),

            excluded_repositories=tuple(
                excluded
            ),
        )

        return tuple(included), coverage

    # =====================================================
    # 06. Repository Filtering
    # =====================================================

    def filter_repositories(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
    ) -> tuple[RepositoryStatistics, ...]:
        """
        Return repositories included in aggregation.

        Applies both standard eligibility filtering
        and explicit repository exclusions.

        Preserves the original public method signature
        for backward compatibility.
        """

        included, _ = (
            self.apply_repository_exclusions(
                repositories
            )
        )

        return included

    # =====================================================
    # 07. Repository Coverage Validation
    # =====================================================

    def validate_repository_coverage(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
        coverage: RepositoryCoverage,
    ) -> None:
        """
        Validate coverage metadata against the included
        repository collection.

        Coverage must be calculated before repository
        language enrichment and passed into snapshot
        creation after successful enrichment.
        """

        if not isinstance(
            coverage,
            RepositoryCoverage,
        ):

            raise ValueError(
                "Invalid repository coverage metadata."
            )

        if not coverage.is_complete:

            raise ValueError(
                "Incomplete repository coverage."
            )

        eligible = (
            self.filter_eligible_repositories(
                repositories
            )
        )

        if len(eligible) != len(repositories):

            raise ValueError(
                "Included repository collection contains "
                "duplicate or ineligible repositories."
            )

        if (
            len(repositories)
            != coverage.included_repositories
        ):

            raise ValueError(
                "Included repository count does not "
                "match repository coverage metadata."
            )

        included_names = {

            self.settings.normalize_repository_name(
                repository.full_name
            )

            for repository in repositories
        }

        # -------------------------------------------------
        # Ensure included repositories are not excluded.
        # -------------------------------------------------

        for repository in repositories:

            if self.settings.is_repository_excluded(
                repository.full_name
            ):

                raise ValueError(
                    "Explicitly excluded repository "
                    "found in included repositories: "
                    f"{repository.full_name}"
                )

        # -------------------------------------------------
        # Validate actual exclusion metadata.
        # -------------------------------------------------

        for exclusion in (
            coverage.excluded_repositories
        ):

            if (
                exclusion.owner.casefold()
                != self.settings.username.casefold()
            ):

                raise ValueError(
                    "Excluded repository does not belong "
                    "to the configured GitHub account."
                )

            configured_reason = (
                self.settings
                .get_repository_exclusion_reason(
                    exclusion.full_name
                )
            )

            if configured_reason is None:

                raise ValueError(
                    "Repository exclusion is not "
                    "explicitly configured: "
                    f"{exclusion.full_name}"
                )

            if configured_reason != exclusion.reason:

                raise ValueError(
                    "Repository exclusion reason does "
                    "not match configured policy: "
                    f"{exclusion.full_name}"
                )

            if (
                exclusion.normalized_full_name
                in included_names
            ):

                raise ValueError(
                    "Repository cannot be both included "
                    "and excluded: "
                    f"{exclusion.full_name}"
                )

    # =====================================================
    # 08. Language Aggregation
    # =====================================================

    def calculate_languages(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
    ) -> tuple[LanguageStatistics, ...]:
        """
        Calculate language distribution using only
        eligible, non-excluded repositories.

        Language percentages are based on source code
        bytes reported by GitHub.
        """

        repositories = (
            self.filter_repositories(
                repositories
            )
        )

        totals: dict[str, int] = defaultdict(int)

        for repository in repositories:

            for language, size in (
                repository.languages.items()
            ):

                if (
                    isinstance(size, int)
                    and not isinstance(size, bool)
                    and size > 0
                ):

                    totals[language] += size

        total_bytes = sum(
            totals.values()
        )

        if total_bytes <= 0:

            return ()

        sorted_languages = sorted(

            totals.items(),

            key=lambda item: (
                -item[1],
                item[0].casefold(),
            ),
        )

        maximum = self.settings.max_languages

        if len(sorted_languages) > maximum:

            visible_languages = (
                sorted_languages[:maximum - 1]
            )

            other_bytes = sum(

                size

                for _, size in (
                    sorted_languages[maximum - 1:]
                )
            )

            visible_languages.append(
                ("Other", other_bytes)
            )

        else:

            visible_languages = sorted_languages

        return tuple(

            LanguageStatistics(

                name=language,

                bytes_count=size,

                percentage=(
                    size / total_bytes * 100
                ),

                color=get_language_color(
                    language
                ),
            )

            for language, size in visible_languages
        )

    # =====================================================
    # 09. Contribution Calendar
    # =====================================================

    def calculate_calendar(
        self,
        contributions: dict[str, Any] | None,
        end_date: date | None = None,
    ) -> ContributionCalendar | None:
        """
        Normalize GitHub contribution calendar data.

        Contribution data is independent of the explicit
        repository exclusion policy.
        """

        if contributions is None:

            return None

        raw_calendar = contributions.get(
            "contributionCalendar"
        )

        if not isinstance(raw_calendar, dict):

            raise ValueError(
                "Contribution calendar is missing."
            )

        weeks = raw_calendar.get("weeks")

        if not isinstance(weeks, list):

            raise ValueError(
                "Contribution calendar weeks are invalid."
            )

        end = end_date or datetime.now(
            timezone.utc
        ).date()

        start = end - timedelta(
            days=self.settings.contribution_days - 1
        )

        contribution_map: dict[
            date, ContributionDay
        ] = {}

        for week in weeks:

            if not isinstance(week, dict):

                raise ValueError(
                    "Invalid contribution week."
                )

            for raw_day in week.get(
                "contributionDays",
                [],
            ):

                try:

                    day_date = date.fromisoformat(
                        raw_day["date"]
                    )

                except (
                    KeyError,
                    TypeError,
                    ValueError,
                ) as error:

                    raise ValueError(
                        "Invalid contribution date."
                    ) from error

                if not start <= day_date <= end:

                    continue

                count = self.optional_integer(
                    raw_day.get(
                        "contributionCount"
                    )
                )

                if count is None:

                    raise ValueError(
                        "Invalid contribution count."
                    )

                level = CONTRIBUTION_LEVELS.get(

                    raw_day.get(
                        "contributionLevel",
                        "NONE",
                    ),

                    0,
                )

                contribution_map[day_date] = (
                    ContributionDay(

                        contribution_date=day_date,

                        count=count,

                        # GitHub uses Sunday = 0.

                        weekday=(
                            day_date.weekday() + 1
                        ) % 7,

                        level=level,
                    )
                )

        days: list[ContributionDay] = []

        current_date = start

        while current_date <= end:

            contribution_day = (
                contribution_map.get(
                    current_date
                )
            )

            if contribution_day is None:

                raise ValueError(
                    "Incomplete contribution calendar: "
                    f"{current_date.isoformat()}"
                )

            days.append(contribution_day)

            current_date += timedelta(days=1)

        return ContributionCalendar(

            start_date=start,

            end_date=end,

            days=tuple(days),
        )

    # =====================================================
    # 10. Contribution Streak
    # =====================================================

    def calculate_streak(
        self,
        calendar: ContributionCalendar | ContributionHistory | None,
    ) -> StreakStatistics | None:

        if calendar is None:

            return None

        days = sorted(

            calendar.days,

            key=lambda item: (
                item.contribution_date
            ),
        )

        if not days:

            return StreakStatistics()

        longest_streak = 0

        longest_start: date | None = None

        longest_end: date | None = None

        running_streak = 0

        running_start: date | None = None

        previous_date: date | None = None

        # -------------------------------------------------
        # Longest Streak
        # -------------------------------------------------

        for day in days:

            if day.count <= 0:

                running_streak = 0

                running_start = None

                previous_date = day.contribution_date

                continue

            consecutive = (

                previous_date is not None

                and day.contribution_date
                == previous_date + timedelta(days=1)
            )

            if running_streak == 0 or not consecutive:

                running_streak = 1

                running_start = (
                    day.contribution_date
                )

            else:

                running_streak += 1

            if running_streak > longest_streak:

                longest_streak = running_streak

                longest_start = running_start

                longest_end = (
                    day.contribution_date
                )

            previous_date = day.contribution_date

        # -------------------------------------------------
        # Current Streak
        # -------------------------------------------------

        day_map = {

            day.contribution_date: day.count

            for day in days
        }

        cursor = calendar.end_date

        # Today's inactivity does not break a streak
        # that was active yesterday.

        today = datetime.now(
            timezone.utc
        ).date()

        if (
            cursor == today
            and day_map.get(cursor, 0) == 0
        ):

            cursor -= timedelta(days=1)

        current_streak = 0

        current_start: date | None = None

        current_end: date | None = None

        while (

            cursor >= calendar.start_date

            and day_map.get(cursor, 0) > 0
        ):

            if current_end is None:

                current_end = cursor

            current_streak += 1

            current_start = cursor

            cursor -= timedelta(days=1)

        return StreakStatistics(

            total_contributions=(
                calendar.total_contributions
            ),

            current_streak=current_streak,

            longest_streak=longest_streak,

            current_streak_start=current_start,

            current_streak_end=current_end,

            longest_streak_start=longest_start,

            longest_streak_end=longest_end,
        )

    # =====================================================
    # 11. GitHub Statistics
    # =====================================================

    def calculate_statistics(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
        contributions: dict[str, Any] | None = None,
        calendar: ContributionCalendar | None = None,
        contribution_history: ContributionHistory | None = None,
    ) -> GitHubStatistics:
        """
        Aggregate repository-based and contribution-based
        statistics.

        Explicit repository exclusions affect:
        - Total stars
        - Total forks
        - Total repositories

        Contribution-based metrics retain GitHub's
        original contribution collection semantics.
        """

        repositories = (
            self.filter_repositories(
                repositories
            )
        )

        # -------------------------------------------------
        # Repository-Based Statistics
        # -------------------------------------------------

        total_stars = sum(

            repository.stars

            for repository in repositories
        )

        total_forks = sum(

            repository.forks

            for repository in repositories
        )

        # -------------------------------------------------
        # Contribution-Based Statistics
        # -------------------------------------------------

        total_commits = None

        total_pull_requests = None

        total_issues = None

        total_reviews = None

        contributed_repositories = None

        total_contributions = None

        if contribution_history is not None:
            if contributions is not None:
                raise ValueError("Cannot combine historical and legacy contributions.")
            return GitHubStatistics(
                total_stars=total_stars,
                total_forks=total_forks,
                total_repositories=len(repositories),
                total_commits=contribution_history.total_commits,
                total_pull_requests=contribution_history.total_pull_requests,
                total_issues=contribution_history.total_issues,
                total_reviews=contribution_history.total_reviews,
                contributed_repositories=contribution_history.contributed_repositories,
                total_contributions=contribution_history.total_contributions,
            )

        if contributions is not None:

            total_commits = self.optional_integer(

                contributions.get(
                    "totalCommitContributions"
                )
            )

            total_pull_requests = (
                self.optional_integer(

                    contributions.get(
                        "totalPullRequestContributions"
                    )
                )
            )

            total_issues = self.optional_integer(

                contributions.get(
                    "totalIssueContributions"
                )
            )

            total_reviews = self.optional_integer(

                contributions.get(
                    "totalPullRequestReviewContributions"
                )
            )

            contributed_repositories = (
                self.optional_integer(

                    contributions.get(
                        "totalRepositoriesWithContributedCommits"
                    )
                )
            )

        if calendar is not None:

            total_contributions = (
                calendar.total_contributions
            )

        return GitHubStatistics(

            total_stars=total_stars,

            total_forks=total_forks,

            total_commits=total_commits,

            total_pull_requests=total_pull_requests,

            total_issues=total_issues,

            total_reviews=total_reviews,

            total_repositories=len(
                repositories
            ),

            contributed_repositories=(
                contributed_repositories
            ),

            total_contributions=total_contributions,
        )

    # =====================================================
    # 12. Statistics Data Scope
    # =====================================================

    def build_data_scope(
        self,
        coverage: RepositoryCoverage,
        contributions_available: bool,
        contribution_history: ContributionHistory | None = None,
    ) -> str:
        """
        Build a transparent description of the statistics
        data scope.

        Repository coverage and contribution scope are
        reported separately.
        """

        scope_parts: list[str] = []

        # -------------------------------------------------
        # Repository Eligibility Scope
        # -------------------------------------------------

        repository_scope = (
            "Owned public repositories"
        )

        if self.settings.exclude_forks:

            repository_scope += ", excluding forks"

        if self.settings.exclude_archived_repositories:

            repository_scope += ", excluding archives"

        scope_parts.append(
            repository_scope
        )

        # -------------------------------------------------
        # Repository Coverage
        # -------------------------------------------------

        if coverage.has_exclusions:

            scope_parts.append(

                f"{coverage.included_repositories}/"

                f"{coverage.eligible_repositories} "

                "eligible repositories included"

                f", {coverage.excluded_repository_count} "

                "explicitly excluded"
            )

        elif not coverage.has_eligible_repositories:

            scope_parts.append(
                "No eligible repositories"
            )

        # -------------------------------------------------
        # Contribution Scope
        # -------------------------------------------------

        if contribution_history is not None:
            scope_parts.append(
                "GitHub-visible account contributions from "
                f"{contribution_history.start_date.isoformat()} to "
                f"{contribution_history.end_date.isoformat()}"
            )
            scope_parts.append(
                f"Activity heatmap: last {min(self.settings.contribution_days, contribution_history.total_days)} days"
            )
        elif contributions_available:

            scope_parts.append(

                "GitHub-visible account contributions "

                f"over {self.settings.contribution_days} days"
            )

        else:

            scope_parts.append(
                "Contribution data unavailable"
            )

        return "; ".join(scope_parts)

    # =====================================================
    # 13. Statistics Snapshot
    # =====================================================

    def create_snapshot(
        self,
        user: GitHubUser,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
        contributions: dict[str, Any] | None = None,
        end_date: date | None = None,
        repository_coverage: RepositoryCoverage | None = None,
        contribution_history: ContributionHistory | None = None,
    ) -> StatisticsSnapshot:
        """
        Create a complete statistics snapshot.

        When repository coverage is provided, repositories
        must represent the successfully processed included
        repository collection.

        When coverage is not provided, the supplied
        repositories are treated as the available candidate
        collection and coverage is calculated from them.

        Production generation must provide coverage
        calculated before language enrichment.
        """

        # -------------------------------------------------
        # Validate Configured GitHub Account
        # -------------------------------------------------

        if (
            user.username.casefold()
            != self.settings.username.casefold()
        ):

            raise ValueError(
                "User does not match configured account."
            )

        # -------------------------------------------------
        # Apply or Validate Repository Coverage
        # -------------------------------------------------

        if repository_coverage is None:

            repositories, coverage = (
                self.apply_repository_exclusions(
                    repositories
                )
            )

        else:

            coverage = repository_coverage

        self.validate_repository_coverage(

            repositories=repositories,

            coverage=coverage,
        )

        # -------------------------------------------------
        # Programming Language Statistics
        # -------------------------------------------------

        languages = self.calculate_languages(
            repositories
        )

        # -------------------------------------------------
        # Contribution Calendar
        # -------------------------------------------------

        if contribution_history is not None:
            if not isinstance(contribution_history, ContributionHistory):
                raise ValueError("Invalid historical contribution data.")
            if contributions is not None:
                raise ValueError("Cannot combine historical and legacy contributions.")
            expected_start = self.settings.resolve_contribution_start_date(user.created_at)
            if contribution_history.start_date != expected_start:
                raise ValueError("Historical contribution start does not match configured scope.")
            expected_end = end_date or datetime.now(timezone.utc).date()
            if contribution_history.end_date != expected_end:
                raise ValueError("Historical contribution end does not match requested date.")
            if expected_end > datetime.now(timezone.utc).date():
                raise ValueError("Historical contribution end cannot be in the future.")
            calendar = contribution_history.create_display_calendar(
                self.settings.contribution_days
            )
            streak = self.calculate_streak(contribution_history)
        else:
            # Preserve the legacy single-window interface for existing callers.
            calendar = self.calculate_calendar(contributions, end_date=end_date)
            streak = self.calculate_streak(calendar)

        # -------------------------------------------------
        # Aggregated GitHub Statistics
        # -------------------------------------------------

        statistics = self.calculate_statistics(

            repositories=repositories,

            contributions=contributions,

            calendar=calendar,
            contribution_history=contribution_history,
        )

        # -------------------------------------------------
        # Validate Aggregated Repository Count
        # -------------------------------------------------

        if (
            statistics.total_repositories
            != coverage.included_repositories
        ):

            raise ValueError(
                "Aggregated repository count does not "
                "match repository coverage."
            )

        # -------------------------------------------------
        # Statistics Scope
        # -------------------------------------------------

        data_scope = self.build_data_scope(

            coverage=coverage,

            contributions_available=(
                contributions is not None or contribution_history is not None
            ),
            contribution_history=contribution_history,
        )

        # -------------------------------------------------
        # Create Final Snapshot
        # -------------------------------------------------

        return StatisticsSnapshot(

            user=user,

            statistics=statistics,

            languages=languages,

            calendar=calendar,

            streak=streak,

            data_scope=data_scope,

            repository_coverage=coverage,
            contribution_history=contribution_history,
        )