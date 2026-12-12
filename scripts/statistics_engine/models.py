
"""
Statistics Engine Domain Models.

Responsibilities:
- GitHub user information
- Repository statistics
- Programming language statistics
- Contribution calendar
- Contribution streak
- Aggregated statistics snapshot
"""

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
# 03. Programming Language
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
# 04. Daily Contribution
# =========================================================

@dataclass(frozen=True)
class ContributionDay:

    contribution_date: date

    count: int

    weekday: int

    level: int = 0


# =========================================================
# 05. Contribution Calendar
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
# 06. Contribution Streak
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
# 07. GitHub Statistics
# =========================================================

@dataclass(frozen=True)
class GitHubStatistics:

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
# 08. Statistics Snapshot
# =========================================================

@dataclass(frozen=True)
class StatisticsSnapshot:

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

    @property
    def generated_date(self) -> str:

        return self.generated_at.strftime(
            "%Y-%m-%d"
        )

    @property
    def generated_timestamp(self) -> str:

        return self.generated_at.isoformat()
