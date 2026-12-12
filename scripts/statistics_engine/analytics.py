
"""
Statistics Analytics Engine.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy

Responsibilities:
- Repository aggregation
- Language distribution
- Contribution calendar normalization
- Current streak calculation
- Longest streak calculation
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
    LanguageStatistics,
    ContributionDay,
    ContributionCalendar,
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
    # 04. Repository Filtering
    # =====================================================

    def filter_repositories(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
    ) -> tuple[RepositoryStatistics, ...]:

        filtered: list[
            RepositoryStatistics
        ] = []

        seen: set[str] = set()

        for repository in repositories:

            if repository.is_private:

                continue

            if (
                self.settings.exclude_forks
                and repository.is_fork
            ):

                continue

            if (
                self.settings.exclude_archived_repositories
                and repository.is_archived
            ):

                continue

            owner = repository.full_name.split(
                "/",
                1,
            )[0]

            if (
                owner.casefold()
                != self.settings.username.casefold()
            ):

                continue

            key = repository.full_name.casefold()

            if key in seen:

                continue

            filtered.append(repository)

            seen.add(key)

        return tuple(filtered)

    # =====================================================
    # 05. Language Aggregation
    # =====================================================

    def calculate_languages(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
    ) -> tuple[LanguageStatistics, ...]:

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

                if size > 0:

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
    # 06. Contribution Calendar
    # =====================================================

    def calculate_calendar(
        self,
        contributions: dict[str, Any] | None,
        end_date: date | None = None,
    ) -> ContributionCalendar | None:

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
    # 07. Contribution Streak
    # =====================================================

    def calculate_streak(
        self,
        calendar: ContributionCalendar | None,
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
    # 08. GitHub Statistics
    # =====================================================

    def calculate_statistics(
        self,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
        contributions: dict[str, Any] | None = None,
        calendar: ContributionCalendar | None = None,
    ) -> GitHubStatistics:

        repositories = (
            self.filter_repositories(
                repositories
            )
        )

        total_stars = sum(

            repository.stars

            for repository in repositories
        )

        total_forks = sum(

            repository.forks

            for repository in repositories
        )

        total_commits = None

        total_pull_requests = None

        total_issues = None

        total_reviews = None

        contributed_repositories = None

        total_contributions = None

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
    # 09. Statistics Snapshot
    # =====================================================

    def create_snapshot(
        self,
        user: GitHubUser,
        repositories: tuple[
            RepositoryStatistics, ...
        ],
        contributions: dict[str, Any] | None = None,
        end_date: date | None = None,
    ) -> StatisticsSnapshot:

        if (
            user.username.casefold()
            != self.settings.username.casefold()
        ):

            raise ValueError(
                "User does not match configured account."
            )

        repositories = (
            self.filter_repositories(
                repositories
            )
        )

        languages = self.calculate_languages(
            repositories
        )

        calendar = self.calculate_calendar(
            contributions,
            end_date=end_date,
        )

        streak = self.calculate_streak(
            calendar
        )

        statistics = self.calculate_statistics(

            repositories=repositories,

            contributions=contributions,

            calendar=calendar,
        )

        if contributions is None:

            data_scope = (
                "Owned public non-fork repositories; "
                "contribution data unavailable"
            )

        else:

            data_scope = (
                "Owned public repositories; "
                "GitHub-visible contributions "
                f"over {self.settings.contribution_days} days"
            )

        return StatisticsSnapshot(

            user=user,

            statistics=statistics,

            languages=languages,

            calendar=calendar,

            streak=streak,

            data_scope=data_scope,
        )
