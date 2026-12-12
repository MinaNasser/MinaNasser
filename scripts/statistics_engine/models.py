"""Statistics Engine Domain Models.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone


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


@dataclass(frozen=True)
class RepositoryStatistics:
    name: str
    full_name: str
    stars: int = 0
    forks: int = 0
    is_private: bool = False
    is_fork: bool = False
    is_archived: bool = False
    languages: dict[str, int] = field(default_factory=dict)


def _validate_count(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer.")


@dataclass(frozen=True)
class RepositoryExclusion:
    """An intentional, documented repository exclusion."""
    full_name: str
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.full_name, str) or not self.full_name.strip():
            raise ValueError("Excluded repository full name is required.")
        if self.full_name != self.full_name.strip():
            raise ValueError("Excluded repository full name must not contain surrounding whitespace.")
        parts = self.full_name.split("/")
        if len(parts) != 2 or not all(parts) or any(c.isspace() for c in self.full_name):
            raise ValueError("Excluded repository must use owner/repository format.")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError("Repository exclusion reason is required.")
        if any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in self.reason):
            raise ValueError("Repository exclusion reason must not contain control characters.")
        object.__setattr__(self, "reason", self.reason.strip())

    @property
    def owner(self) -> str:
        return self.full_name.split("/", 1)[0]

    @property
    def repository_name(self) -> str:
        return self.full_name.split("/", 1)[1]

    @property
    def normalized_full_name(self) -> str:
        return self.full_name.casefold()


@dataclass(frozen=True)
class RepositoryCoverage:
    """Repository-count coverage after standard eligibility filtering."""
    eligible_repositories: int = 0
    included_repositories: int = 0
    excluded_repositories: tuple[RepositoryExclusion, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        self._validate_counts()
        self._normalize_exclusions()
        self._validate_exclusions()
        self._validate_coverage()

    def _validate_counts(self) -> None:
        _validate_count("Eligible repositories", self.eligible_repositories)
        _validate_count("Included repositories", self.included_repositories)
        if self.included_repositories > self.eligible_repositories:
            raise ValueError("Included repository count cannot exceed eligible repository count.")

    def _normalize_exclusions(self) -> None:
        if not isinstance(self.excluded_repositories, (tuple, list)):
            raise ValueError("Excluded repositories must be a tuple or list.")
        object.__setattr__(self, "excluded_repositories", tuple(self.excluded_repositories))

    def _validate_exclusions(self) -> None:
        seen: set[str] = set()
        for repository in self.excluded_repositories:
            if not isinstance(repository, RepositoryExclusion):
                raise ValueError("Excluded repositories must contain RepositoryExclusion instances.")
            if repository.normalized_full_name in seen:
                raise ValueError(f"Duplicate excluded repository: {repository.full_name}")
            seen.add(repository.normalized_full_name)

    def _validate_coverage(self) -> None:
        if self.excluded_repository_count > self.eligible_repositories:
            raise ValueError("Excluded repository count cannot exceed eligible repository count.")
        if not self.is_complete:
            raise ValueError("Incomplete repository coverage. Eligible repositories must equal included repositories plus explicitly excluded repositories.")

    @property
    def excluded_repository_count(self) -> int:
        return len(self.excluded_repositories)

    @property
    def accounted_repository_count(self) -> int:
        return self.included_repositories + self.excluded_repository_count

    @property
    def unaccounted_repository_count(self) -> int:
        return self.eligible_repositories - self.accounted_repository_count

    @property
    def has_exclusions(self) -> bool:
        return self.excluded_repository_count > 0

    @property
    def has_eligible_repositories(self) -> bool:
        return self.eligible_repositories > 0

    @property
    def has_included_repositories(self) -> bool:
        return self.included_repositories > 0

    @property
    def coverage_percentage(self) -> float | None:
        return self.included_repositories / self.eligible_repositories * 100 if self.has_eligible_repositories else None

    @property
    def exclusion_percentage(self) -> float | None:
        return self.excluded_repository_count / self.eligible_repositories * 100 if self.has_eligible_repositories else None

    @property
    def formatted_coverage_percentage(self) -> str:
        value = self.coverage_percentage
        return "N/A" if value is None else f"{value:.2f}%"

    @property
    def formatted_exclusion_percentage(self) -> str:
        value = self.exclusion_percentage
        return "N/A" if value is None else f"{value:.2f}%"

    @property
    def is_complete(self) -> bool:
        return self.accounted_repository_count == self.eligible_repositories

    @property
    def has_full_coverage(self) -> bool:
        return self.has_eligible_repositories and self.is_complete and not self.has_exclusions

    @property
    def coverage_label(self) -> str:
        return f"{self.included_repositories}/{self.eligible_repositories} repositories"

    @property
    def summary(self) -> str:
        return (f"{self.included_repositories} of {self.eligible_repositories} eligible repositories included"
                f" | {self.excluded_repository_count} excluded | Coverage: {self.formatted_coverage_percentage}")

    def get_exclusion(self, full_name: str) -> RepositoryExclusion | None:
        if not isinstance(full_name, str):
            raise ValueError("Repository full name must be a string.")
        normalized_name = full_name.strip().casefold()
        return next((r for r in self.excluded_repositories if r.normalized_full_name == normalized_name), None)

    def is_repository_excluded(self, full_name: str) -> bool:
        return self.get_exclusion(full_name) is not None

    @property
    def excluded_repository_names(self) -> tuple[str, ...]:
        return tuple(r.full_name for r in self.excluded_repositories)


@dataclass(frozen=True)
class LanguageStatistics:
    name: str
    bytes_count: int
    percentage: float
    color: str

    @property
    def formatted_percentage(self) -> str:
        return f"{self.percentage:.1f}%"


@dataclass(frozen=True)
class ContributionDay:
    contribution_date: date
    count: int
    weekday: int
    level: int = 0


@dataclass(frozen=True)
class ContributionCalendar:
    start_date: date
    end_date: date
    days: tuple[ContributionDay, ...] = field(default_factory=tuple)

    @property
    def total_contributions(self) -> int:
        return sum(day.count for day in self.days)

    @property
    def active_days(self) -> int:
        return sum(1 for day in self.days if day.count > 0)

    @property
    def total_days(self) -> int:
        return len(self.days)

    @property
    def maximum_daily_contributions(self) -> int:
        return max((day.count for day in self.days), default=0)

    @property
    def average_daily_contributions(self) -> float:
        return self.total_contributions / len(self.days) if self.days else 0.0


# Historical contribution models

def _validate_period(start: date, end: date) -> None:
    if type(start) is not date or type(end) is not date or start > end:
        raise ValueError("Invalid historical contribution period.")


@dataclass(frozen=True)
class ContributionQueryWindow:
    """Inclusive dates for one GraphQL query."""
    start_date: date
    end_date: date

    def __post_init__(self) -> None:
        _validate_period(self.start_date, self.end_date)
        if self.total_days > 365:
            raise ValueError("Contribution query window cannot exceed 365 days.")

    @property
    def total_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    @property
    def label(self) -> str:
        return f"{self.start_date.isoformat()} to {self.end_date.isoformat()}"


@dataclass(frozen=True)
class ContributionHistoryCoverage:
    """Coverage of successfully retrieved, contiguous query windows."""
    start_date: date
    end_date: date
    windows: tuple[ContributionQueryWindow, ...]

    def __post_init__(self) -> None:
        _validate_period(self.start_date, self.end_date)
        object.__setattr__(self, "windows", tuple(self.windows))
        if not self.windows:
            raise ValueError("Historical contribution windows are required.")
        covered = 0
        for window in self.windows:
            if not isinstance(window, ContributionQueryWindow):
                raise ValueError("Invalid contribution query window.")
            if (window.start_date - self.start_date).days != covered:
                raise ValueError("Historical contribution windows contain a gap or overlap.")
            covered += window.total_days
        if self.windows[-1].end_date != self.end_date:
            raise ValueError("Historical contribution coverage does not reach the requested end date.")

    @property
    def total_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    @property
    def covered_days(self) -> int:
        return sum(window.total_days for window in self.windows)

    @property
    def total_windows(self) -> int:
        return len(self.windows)

    @property
    def is_complete(self) -> bool:
        return self.covered_days == self.total_days

    @property
    def coverage_percentage(self) -> float:
        return self.covered_days / self.total_days * 100

    @property
    def summary(self) -> str:
        return (f"{self.start_date.isoformat()} to {self.end_date.isoformat()}"
                f" | {self.covered_days:,} days | {self.total_windows} query windows"
                f" | Coverage: {self.coverage_percentage:.2f}%")


@dataclass(frozen=True)
class ContributionHistory:
    """Complete daily GitHub-visible history for the requested period.

    Unique contributed repositories must not be summed across windows.
    """
    start_date: date
    end_date: date
    days: tuple[ContributionDay, ...]
    coverage: ContributionHistoryCoverage
    total_commits: int
    total_pull_requests: int
    total_issues: int
    total_reviews: int
    contributed_repositories: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "days", tuple(self.days))
        self._validate_period()
        self._validate_coverage()
        self._validate_daily_contributions()
        self._validate_contribution_totals()

    def _validate_period(self) -> None:
        _validate_period(self.start_date, self.end_date)

    def _validate_coverage(self) -> None:
        if not isinstance(self.coverage, ContributionHistoryCoverage):
            raise ValueError("Historical contribution coverage is required.")
        if self.coverage.start_date != self.start_date or self.coverage.end_date != self.end_date:
            raise ValueError("Historical contribution coverage does not match the requested period.")
        if not self.coverage.is_complete:
            raise ValueError("Historical contribution coverage is incomplete.")

    def _validate_daily_contributions(self) -> None:
        if len(self.days) != self.total_days:
            raise ValueError("Historical contribution day count does not match the requested period.")
        for index, day in enumerate(self.days):
            if not isinstance(day, ContributionDay):
                raise ValueError("Invalid historical contribution day.")
            if day.contribution_date != self.start_date + timedelta(days=index):
                raise ValueError("Historical contribution dates contain a gap, duplicate, or invalid ordering.")
            _validate_count("Daily contribution count", day.count)
            _validate_count("Contribution weekday", day.weekday)
            _validate_count("Contribution level", day.level)
            if day.weekday > 6:
                raise ValueError("Invalid contribution weekday.")
            if day.level > 4:
                raise ValueError("Invalid contribution level.")

    def _validate_contribution_totals(self) -> None:
        totals = {"Commits": self.total_commits, "Pull requests": self.total_pull_requests,
                  "Issues": self.total_issues, "Reviews": self.total_reviews}
        if self.contributed_repositories is not None:
            totals["Contributed repositories"] = self.contributed_repositories
        for name, value in totals.items():
            _validate_count(name, value)

    @property
    def total_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    @property
    def total_contributions(self) -> int:
        return sum(day.count for day in self.days)

    @property
    def active_days(self) -> int:
        return sum(1 for day in self.days if day.count > 0)

    @property
    def inactive_days(self) -> int:
        return self.total_days - self.active_days

    @property
    def activity_percentage(self) -> float:
        return self.active_days / self.total_days * 100

    @property
    def maximum_daily_contributions(self) -> int:
        return max((day.count for day in self.days), default=0)

    @property
    def average_daily_contributions(self) -> float:
        return self.total_contributions / self.total_days

    @property
    def first_contribution_date(self) -> date | None:
        return next((day.contribution_date for day in self.days if day.count > 0), None)

    @property
    def last_contribution_date(self) -> date | None:
        return next((day.contribution_date for day in reversed(self.days) if day.count > 0), None)

    @property
    def period_label(self) -> str:
        return f"{self.start_date.isoformat()} to {self.end_date.isoformat()}"

    def create_display_calendar(self, display_days: int = 365) -> ContributionCalendar:
        if not isinstance(display_days, int) or isinstance(display_days, bool) or not 1 <= display_days <= 365:
            raise ValueError("Display calendar must contain between 1 and 365 days.")
        selected_days = self.days[-display_days:]
        return ContributionCalendar(selected_days[0].contribution_date, self.end_date, selected_days)


@dataclass(frozen=True)
class StreakStatistics:
    total_contributions: int = 0
    current_streak: int = 0
    longest_streak: int = 0
    current_streak_start: date | None = None
    current_streak_end: date | None = None
    longest_streak_start: date | None = None
    longest_streak_end: date | None = None


@dataclass(frozen=True)
class GitHubStatistics:
    """Repository metrics and GitHub-visible contribution metrics."""
    total_stars: int = 0
    total_forks: int = 0
    total_commits: int | None = None
    total_pull_requests: int | None = None
    total_issues: int | None = None
    total_reviews: int | None = None
    total_repositories: int = 0
    contributed_repositories: int | None = None
    total_contributions: int | None = None


@dataclass(frozen=True)
class StatisticsSnapshot:
    """Unified statistics, repository coverage and historical contribution data."""
    user: GitHubUser
    statistics: GitHubStatistics
    languages: tuple[LanguageStatistics, ...] = field(default_factory=tuple)
    calendar: ContributionCalendar | None = None
    streak: StreakStatistics | None = None
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    data_scope: str = "Public GitHub data"
    repository_coverage: RepositoryCoverage | None = None
    contribution_history: ContributionHistory | None = None

    def __post_init__(self) -> None:
        self._validate_repository_coverage()
        self._validate_contribution_history()

    def _validate_repository_coverage(self) -> None:
        if self.repository_coverage is None:
            return
        if not isinstance(self.repository_coverage, RepositoryCoverage):
            raise ValueError("Repository coverage must be a RepositoryCoverage instance.")
        if self.statistics.total_repositories != self.repository_coverage.included_repositories:
            raise ValueError("Statistics repository count does not match included repository coverage.")

    def _validate_contribution_history(self) -> None:
        history = self.contribution_history
        if history is None:
            return
        if not isinstance(history, ContributionHistory):
            raise ValueError("Invalid historical contribution data.")
        for name in ("total_contributions", "total_commits", "total_pull_requests", "total_issues", "total_reviews", "contributed_repositories"):
            if getattr(self.statistics, name) != getattr(history, name):
                raise ValueError("Aggregated statistics do not match historical contribution totals.")
        if self.streak is not None and self.streak.total_contributions != history.total_contributions:
            raise ValueError("Streak contribution total does not match historical contribution data.")
        if self.calendar is not None:
            if self.calendar.start_date < history.start_date or self.calendar.end_date != history.end_date:
                raise ValueError("Display calendar is outside the historical contribution period.")
            if self.calendar != history.create_display_calendar(self.calendar.total_days):
                raise ValueError("Display calendar does not match historical contribution data.")

    @property
    def generated_date(self) -> str:
        return self.generated_at.strftime("%Y-%m-%d")

    @property
    def generated_timestamp(self) -> str:
        return self.generated_at.isoformat()

    @property
    def has_repository_coverage(self) -> bool:
        return self.repository_coverage is not None

    @property
    def has_repository_exclusions(self) -> bool:
        return self.repository_coverage.has_exclusions if self.repository_coverage is not None else False

    @property
    def eligible_repository_count(self) -> int | None:
        return self.repository_coverage.eligible_repositories if self.repository_coverage is not None else None

    @property
    def included_repository_count(self) -> int:
        return self.repository_coverage.included_repositories if self.repository_coverage is not None else self.statistics.total_repositories

    @property
    def excluded_repository_count(self) -> int | None:
        return self.repository_coverage.excluded_repository_count if self.repository_coverage is not None else None

    @property
    def repository_coverage_percentage(self) -> float | None:
        return self.repository_coverage.coverage_percentage if self.repository_coverage is not None else None

    @property
    def formatted_repository_coverage(self) -> str:
        return self.repository_coverage.formatted_coverage_percentage if self.repository_coverage is not None else "N/A"

    @property
    def repository_coverage_summary(self) -> str:
        return self.repository_coverage.summary if self.repository_coverage is not None else "Repository coverage metadata is unavailable."

    @property
    def repository_exclusions(self) -> tuple[RepositoryExclusion, ...]:
        return self.repository_coverage.excluded_repositories if self.repository_coverage is not None else ()

    @property
    def has_contribution_history(self) -> bool:
        return self.contribution_history is not None

    @property
    def contribution_start_date(self) -> date | None:
        if self.contribution_history is not None:
            return self.contribution_history.start_date
        return self.calendar.start_date if self.calendar is not None else None

    @property
    def contribution_end_date(self) -> date | None:
        if self.contribution_history is not None:
            return self.contribution_history.end_date
        return self.calendar.end_date if self.calendar is not None else None

    @property
    def historical_contribution_days(self) -> int | None:
        return self.contribution_history.total_days if self.contribution_history is not None else None

    @property
    def historical_query_windows(self) -> int | None:
        return self.contribution_history.coverage.total_windows if self.contribution_history is not None else None

    @property
    def contribution_history_summary(self) -> str:
        return self.contribution_history.coverage.summary if self.contribution_history is not None else "Historical contribution data is unavailable."
