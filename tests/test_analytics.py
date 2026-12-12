"""Historical contribution analytics regression tests (V1.1.0).

Run from the repository root: python -m unittest tests.test_analytics -v
All fixtures are synthetic; no network or production assets are used.
"""
from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from statistics_engine.analytics import StatisticsAnalytics
from statistics_engine.config import Settings
from statistics_engine.models import (
    ContributionDay, ContributionHistory, ContributionHistoryCoverage,
    ContributionQueryWindow, GitHubUser, RepositoryStatistics,
)

START = date(2023, 12, 18)


def make_history(counts, start=START):
    counts = tuple(counts)
    end = start + timedelta(days=len(counts) - 1)
    windows = tuple(
        ContributionQueryWindow(start + timedelta(days=i),
                                min(end, start + timedelta(days=i + 364)))
        for i in range(0, len(counts), 365)
    )
    days = tuple(
        ContributionDay(d, count, (d.weekday() + 1) % 7, int(count > 0))
        for i, count in enumerate(counts)
        for d in (start + timedelta(days=i),)
    )
    return ContributionHistory(start, end, days,
        ContributionHistoryCoverage(start, end, windows),
        total_commits=sum(counts), total_pull_requests=0,
        total_issues=0, total_reviews=0)


class HistoricalAnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(username='MinaNasser', token='', contribution_days=365)
        self.analytics = StatisticsAnalytics(self.settings)
        self.user = GitHubUser('MinaNasser', 'Test User', '', '',
                               created_at='2023-12-18T12:00:00Z')

    def snapshot(self, history, **kwargs):
        return self.analytics.create_snapshot(self.user, (),
            end_date=history.end_date, contribution_history=history, **kwargs)

    def test_streak_exceeds_one_year(self):
        history = make_history([1] * 800)
        streak = self.analytics.calculate_streak(history)
        self.assertEqual(streak.current_streak, 800)
        self.assertEqual(streak.longest_streak, 800)
        self.assertEqual(streak.current_streak_start, START)
        self.assertEqual(streak.longest_streak_end, history.end_date)

    def test_longest_streak_can_be_outside_display_period(self):
        history = make_history([1] * 400 + [0] * 370 + [2] * 5)
        streak = self.analytics.calculate_streak(history)
        self.assertEqual(streak.longest_streak, 400)
        self.assertEqual(streak.current_streak, 5)
        self.assertEqual(streak.longest_streak_end, START + timedelta(days=399))
        self.assertEqual(streak.current_streak_start, history.end_date - timedelta(days=4))

    def test_inactive_history(self):
        streak = self.analytics.calculate_streak(make_history([0] * 400))
        self.assertEqual((streak.current_streak, streak.longest_streak), (0, 0))
        self.assertIsNone(streak.current_streak_start)
        self.assertIsNone(streak.longest_streak_end)

    def test_today_zero_preserves_yesterday_streak(self):
        today = date(2025, 3, 1)
        history = make_history([1, 1, 0], today - timedelta(days=2))
        with patch('statistics_engine.analytics.datetime') as clock:
            clock.now.return_value = datetime(2025, 3, 1, tzinfo=timezone.utc)
            streak = self.analytics.calculate_streak(history)
        self.assertEqual(streak.current_streak, 2)
        self.assertEqual(streak.current_streak_end, today - timedelta(days=1))

    def test_past_inactivity_breaks_streak(self):
        streak = self.analytics.calculate_streak(make_history([1, 1, 0]))
        self.assertEqual(streak.current_streak, 0)
        self.assertEqual(streak.longest_streak, 2)

    def test_leap_day_is_consecutive(self):
        history = make_history([1, 2, 3], date(2024, 2, 28))
        self.assertEqual(history.days[1].contribution_date, date(2024, 2, 29))
        self.assertEqual(self.analytics.calculate_streak(history).longest_streak, 3)

    def test_snapshot_separates_history_and_display(self):
        history = make_history([2] * 800)
        snapshot = self.snapshot(history)
        self.assertEqual(snapshot.statistics.total_contributions, 1600)
        self.assertEqual(snapshot.statistics.total_commits, 1600)
        self.assertEqual(snapshot.streak.current_streak, 800)
        self.assertEqual(snapshot.calendar.total_days, 365)
        self.assertEqual(snapshot.calendar.total_contributions, 730)
        self.assertEqual(snapshot.calendar.days, history.days[-365:])
        self.assertEqual(snapshot.contribution_history, history)
        self.assertIsNone(snapshot.statistics.contributed_repositories)

    def test_all_historical_metric_fields(self):
        history = replace(make_history([10] * 400), total_commits=2000,
                          total_pull_requests=100, total_issues=50, total_reviews=25)
        stats = self.snapshot(history).statistics
        self.assertEqual((stats.total_commits, stats.total_pull_requests,
                          stats.total_issues, stats.total_reviews), (2000, 100, 50, 25))

    def test_short_history_is_not_padded(self):
        self.assertEqual(self.snapshot(make_history([1] * 10)).calendar.total_days, 10)

    def test_custom_display_length(self):
        analytics = StatisticsAnalytics(replace(self.settings, contribution_days=30))
        history = make_history([1] * 400)
        snapshot = analytics.create_snapshot(self.user, (), end_date=history.end_date,
                                             contribution_history=history)
        self.assertEqual(snapshot.calendar.total_days, 30)
        self.assertEqual(snapshot.streak.longest_streak, 400)

    def test_wrong_history_start_rejected(self):
        with self.assertRaises(ValueError):
            self.snapshot(make_history([1] * 10, START + timedelta(days=1)))

    def test_wrong_history_end_rejected(self):
        history = make_history([1] * 10)
        with self.assertRaises(ValueError):
            self.analytics.create_snapshot(self.user, (), contribution_history=history,
                                           end_date=history.end_date + timedelta(days=1))

    def test_legacy_and_history_cannot_be_mixed(self):
        with self.assertRaises(ValueError):
            self.snapshot(make_history([1]), contributions={})

    def test_snapshot_rejects_inconsistent_total(self):
        snapshot = self.snapshot(make_history([1] * 400))
        with self.assertRaises(ValueError):
            replace(snapshot, statistics=replace(snapshot.statistics, total_contributions=399))

    def test_snapshot_rejects_inconsistent_calendar(self):
        snapshot = self.snapshot(make_history([1] * 400))
        calendar = replace(snapshot.calendar, days=snapshot.calendar.days[:-1])
        with self.assertRaises(ValueError):
            replace(snapshot, calendar=calendar)

    def test_repository_exclusion_does_not_reduce_history(self):
        history = make_history([1] * 400)
        repos = (RepositoryStatistics('Netflix-colon', 'MinaNasser/Netflix-colon', stars=99),
                 RepositoryStatistics('allowed', 'MinaNasser/allowed', stars=5))
        snapshot = self.analytics.create_snapshot(self.user, repos,
            end_date=history.end_date, contribution_history=history)
        self.assertEqual(snapshot.statistics.total_stars, 5)
        self.assertEqual(snapshot.statistics.total_repositories, 1)
        self.assertEqual(snapshot.statistics.total_contributions, 400)
        self.assertEqual(snapshot.repository_coverage.excluded_repository_count, 1)


class HistoricalModelTests(unittest.TestCase):
    def test_complete_coverage(self):
        history = make_history([1] * 800)
        self.assertEqual(history.coverage.total_windows, 3)
        self.assertEqual(history.coverage.covered_days, 800)
        self.assertTrue(history.coverage.is_complete)
        self.assertEqual(history.coverage.coverage_percentage, 100.0)

    def test_gap_and_overlap_rejected(self):
        for offset in (1, 3):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                ContributionHistoryCoverage(START, START + timedelta(days=4), (
                    ContributionQueryWindow(START, START + timedelta(days=1)),
                    ContributionQueryWindow(START + timedelta(days=offset), START + timedelta(days=4))))

    def test_missing_and_duplicate_days_rejected(self):
        history = make_history([1, 2, 3])
        for days in (history.days[:-1], (history.days[0], history.days[0], history.days[2])):
            with self.subTest(days=days), self.assertRaises(ValueError):
                replace(history, days=days)

    def test_invalid_daily_count_rejected(self):
        history = make_history([1])
        for count in (-1, True, 1.5):
            with self.subTest(count=count), self.assertRaises(ValueError):
                replace(history, days=(replace(history.days[0], count=count),))

    def test_invalid_window_rejected(self):
        for end in (START - timedelta(days=1), START + timedelta(days=365)):
            with self.subTest(end=end), self.assertRaises(ValueError):
                ContributionQueryWindow(START, end)

    def test_invalid_display_length_rejected(self):
        history = make_history([1])
        for length in (0, 366, True):
            with self.subTest(length=length), self.assertRaises(ValueError):
                history.create_display_calendar(length)


if __name__ == '__main__':
    unittest.main(verbosity=2)
