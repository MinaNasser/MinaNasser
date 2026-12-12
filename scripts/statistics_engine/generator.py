"""
Statistics Generator.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0

Responsibilities:
- Statistics generation orchestration
- GitHub data retrieval
- Authentication validation
- API rate limit validation
- Explicit repository exclusion policy
- Repository coverage reporting
- Repository progress diagnostics
- Historical contribution retrieval and validation
- Analytics processing
- SVG rendering
- Asset validation
- Safe file publishing
- Generation reporting
"""

from __future__ import annotations

import os
import shutil
import tempfile

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from .config import (
    Settings,
    STATISTICS_ASSETS,
)

from .github_client import (
    GitHubClient,
    GitHubAPIError,
    GitHubAuthenticationError,
    GitHubRateLimitError,
    GitHubResponseError,
)

from .analytics import StatisticsAnalytics

from .models import (
    GitHubUser,
    ContributionHistory,
    RepositoryStatistics,
    RepositoryCoverage,
    StatisticsSnapshot,
)

from .svg_renderer import SVGRenderer


# =========================================================
# 01. Generation Result
# =========================================================

@dataclass(frozen=True)
class GenerationResult:

    snapshot: StatisticsSnapshot

    generated_files: tuple[Path, ...]

    elapsed_seconds: float

    @property
    def total_files(self) -> int:

        return len(self.generated_files)

    @property
    def total_bytes(self) -> int:

        return sum(
            path.stat().st_size
            for path in self.generated_files
        )


# =========================================================
# 02. Statistics Generator
# =========================================================

class StatisticsGenerator:

    def __init__(
        self,
        settings: Settings,
    ) -> None:

        self.settings = settings

        self.settings.validate()

        self.client = GitHubClient(settings)

        self.analytics = StatisticsAnalytics(
            settings
        )

    # =====================================================
    # 03. Logging
    # =====================================================

    @staticmethod
    def log(
        message: str,
        level: str = "INFO",
    ) -> None:

        print(
            f"[{level}] {message}",
            flush=True,
        )

    # =====================================================
    # 04. Authentication Validation
    # =====================================================

    def validate_authentication(self) -> None:

        if not self.settings.is_authenticated:

            raise GitHubAuthenticationError(
                "Full statistics generation requires "
                "a GitHub API token. Set GITHUB_TOKEN "
                "or STATISTICS_TOKEN."
            )

        self.log(
            "GitHub authentication configured."
        )

    # =====================================================
    # 05. Rate Limit Validation
    # =====================================================

    def validate_rate_limit(
        self,
        required_requests: int,
    ) -> None:

        if required_requests < 0:

            raise ValueError(
                "Required API requests cannot be negative."
            )

        response = self.client.get_rate_limit()

        resources = response.get(
            "resources",
            {},
        )

        if not isinstance(resources, dict):

            raise GitHubResponseError(
                "Invalid GitHub rate limit resources."
            )

        core = resources.get(
            "core",
            {},
        )

        if not isinstance(core, dict):

            raise GitHubResponseError(
                "Invalid GitHub REST rate limit data."
            )

        remaining = core.get(
            "remaining"
        )

        limit = core.get(
            "limit"
        )

        reset_timestamp = core.get(
            "reset"
        )

        if (
            not isinstance(remaining, int)
            or isinstance(remaining, bool)
            or remaining < 0
        ):

            raise GitHubRateLimitError(
                "Unable to determine API rate limit."
            )

        self.log(
            f"REST API requests remaining: "
            f"{remaining:,}"
        )

        if (
            isinstance(limit, int)
            and not isinstance(limit, bool)
            and limit > 0
        ):

            self.log(
                f"REST API request limit: "
                f"{limit:,}"
            )

        self.log(
            f"Estimated REST requests required: "
            f"{required_requests:,}"
        )

        if (
            isinstance(reset_timestamp, int)
            and not isinstance(reset_timestamp, bool)
            and reset_timestamp > 0
        ):

            try:

                reset_at = datetime.fromtimestamp(
                    reset_timestamp,
                    tz=timezone.utc,
                )

            except (
                ValueError,
                OverflowError,
                OSError,
            ):

                self.log(
                    "Invalid REST rate limit reset timestamp.",
                    "WARNING",
                )

            else:

                self.log(
                    "REST API rate limit resets at: "
                    f"{reset_at:%Y-%m-%d %H:%M:%S} UTC"
                )

        if remaining < required_requests:

            raise GitHubRateLimitError(
                "Insufficient API rate limit. "
                f"Required: {required_requests}, "
                f"remaining: {remaining}."
            )

        self.log(
            "REST API rate limit validation passed.",
            "SUCCESS",
        )

    # =====================================================
    # 06. Fetch GitHub User
    # =====================================================

    def fetch_user(self) -> GitHubUser:

        started_at = perf_counter()

        self.log(
            f"Fetching GitHub user: "
            f"{self.settings.username}"
        )

        user = self.client.get_user()

        if (
            user.username.casefold()
            != self.settings.username.casefold()
        ):

            raise GitHubResponseError(
                "GitHub account mismatch."
            )

        elapsed = (
            perf_counter() - started_at
        )

        self.log(
            f"Connected to @{user.username} "
            f"({elapsed:.2f}s)",
            "SUCCESS",
        )

        return user

    # =====================================================
    # 07. Fetch Repository Metadata
    # =====================================================

    def fetch_repositories(
        self,
    ) -> tuple[RepositoryStatistics, ...]:

        started_at = perf_counter()

        self.log(
            "Fetching public repository metadata."
        )

        repositories = self.client.get_repositories(
            include_languages=False
        )

        elapsed = (
            perf_counter() - started_at
        )

        self.log(
            f"Eligible repositories: "
            f"{len(repositories)}"
        )

        self.log(
            f"Repository metadata retrieved "
            f"in {elapsed:.2f}s.",
            "SUCCESS",
        )

        return repositories

    # =====================================================
    # 08. Prepare Repository Coverage
    # =====================================================

    def prepare_repositories(
        self,
        repositories: tuple[RepositoryStatistics, ...],
    ) -> tuple[tuple[RepositoryStatistics, ...], RepositoryCoverage]:
        """Apply explicit exclusions before any language requests."""

        included, coverage = self.analytics.apply_repository_exclusions(
            repositories
        )

        self.analytics.validate_repository_coverage(included, coverage)

        for exclusion in coverage.excluded_repositories:
            self.log(
                f"Explicitly excluded: {exclusion.full_name} | "
                f"Reason: {exclusion.reason}",
                "WARNING",
            )

        self.log(coverage.summary)

        return included, coverage

    # =====================================================
    # Repository Language Enrichment
    # =====================================================

    def enrich_repositories(
        self,
        repositories: tuple[RepositoryStatistics, ...],
    ) -> tuple[RepositoryStatistics, ...]:

        started_at = perf_counter()

        # Reject excluded repositories before making any language request.
        for repository in repositories:
            if self.settings.is_repository_excluded(repository.full_name):
                raise GitHubResponseError(
                    "Excluded repository passed to language enrichment: "
                    f"{repository.full_name}"
                )

        total_repositories = len(
            repositories
        )

        if total_repositories == 0:

            self.log(
                "No included repositories to enrich.",
                "WARNING",
            )

            return ()

        self.log(
            "Fetching repository language statistics."
        )

        self.log(
            f"Repositories to process: "
            f"{total_repositories}"
        )

        self.log(
            f"Request interval: "
            f"{self.settings.request_interval:.2f}s"
        )

        enriched_repositories: list[
            RepositoryStatistics
        ] = []

        for index, repository in enumerate(
            repositories,
            start=1,
        ):

            repository_started_at = (
                perf_counter()
            )

            self.log(
                f"[{index}/{total_repositories}] "
                f"Fetching languages: "
                f"{repository.full_name}"
            )

            try:

                languages = (
                    self.client.get_repository_languages(
                        repository.full_name
                    )
                )

            except GitHubAPIError:

                self.log(
                    f"[{index}/{total_repositories}] "
                    "Repository language retrieval failed: "
                    f"{repository.full_name}",
                    "ERROR",
                )

                self.log(
                    f"Successfully processed repositories: "
                    f"{len(enriched_repositories)}/"
                    f"{total_repositories}",
                    "ERROR",
                )

                self.log(
                    "Statistics generation aborted. "
                    "Incomplete repository statistics "
                    "will not be published.",
                    "ERROR",
                )

                # Preserve the original exception type
                # and GitHub Client diagnostics.

                raise

            enriched_repositories.append(

                replace(

                    repository,

                    languages=languages,
                )
            )

            repository_elapsed = (

                perf_counter()
                - repository_started_at
            )

            progress = (

                index
                / total_repositories
                * 100
            )

            self.log(

                f"[{index}/{total_repositories}] "
                f"Processed: {repository.full_name} | "
                f"Languages: {len(languages)} | "
                f"Progress: {progress:.1f}% | "
                f"Duration: {repository_elapsed:.2f}s",

                "SUCCESS",
            )

        if (
            len(enriched_repositories)
            != total_repositories
        ):

            raise GitHubResponseError(
                "Repository statistics are incomplete."
            )

        elapsed = (
            perf_counter() - started_at
        )

        self.log(

            f"Repository language statistics completed. "
            f"Processed: {len(enriched_repositories)}/"
            f"{total_repositories} | "
            f"Duration: {elapsed:.2f}s",

            "SUCCESS",
        )

        return tuple(
            enriched_repositories
        )

    # =====================================================
    # 09. Fetch Contribution Statistics
    # =====================================================

    def fetch_contributions(self, user: GitHubUser) -> ContributionHistory:
        """Retrieve complete account history; never fall back to one year."""
        started_at = perf_counter()
        end_date = datetime.now(timezone.utc).date()
        start_date = self.settings.resolve_contribution_start_date(user.created_at)
        self.log(f"Historical contribution period: {start_date} to {end_date}")
        self.log(f"Display calendar: {self.settings.contribution_days} days")
        history = self.client.get_contribution_history(user=user, end_date=end_date)
        if datetime.now(timezone.utc).date() != end_date:
            raise GitHubResponseError(
                "UTC date changed during contribution retrieval. Please retry generation."
            )
        if not isinstance(history, ContributionHistory):
            raise GitHubResponseError("Historical contribution data is unavailable.")
        if (history.start_date != start_date or history.end_date != end_date
                or not history.coverage.is_complete):
            raise GitHubResponseError("Historical contribution coverage is incomplete or mismatched.")
        self.log(f"Historical contribution coverage: {history.coverage.summary}")
        self.log(f"Historical contributions: {history.total_contributions:,}")
        self.log(f"Contribution history retrieved in {perf_counter() - started_at:.2f}s.", "SUCCESS")
        return history

    # =====================================================
    # 10. Fetch Statistics Snapshot
    # =====================================================

    def fetch_snapshot(self) -> StatisticsSnapshot:

        started_at = perf_counter()

        self.validate_authentication()

        # Step 01 — GitHub user profile.

        user = self.fetch_user()

        # Step 02 — Public repository metadata.

        repositories = self.fetch_repositories()

        # Apply explicit exclusions before estimating quota or fetching languages.
        repositories, coverage = self.prepare_repositories(repositories)

        # Step 03 — Validate remaining REST API quota.
        #
        # Reserve requests for repository languages
        # and a small safety margin.

        required_requests = (

            len(repositories) + 5
        )

        self.validate_rate_limit(
            required_requests
        )

        # Step 04 — Repository language statistics.

        enriched_repositories = (

            self.enrich_repositories(
                repositories
            )
        )

        # Verify enrichment preserved the exact included repository identities.
        if tuple(repo.full_name.casefold() for repo in enriched_repositories) != tuple(
            repo.full_name.casefold() for repo in repositories
        ):
            raise GitHubResponseError("Repository identities changed during enrichment.")

        self.analytics.validate_repository_coverage(enriched_repositories, coverage)

        # Step 05 — Contribution statistics.

        history = self.fetch_contributions(user)

        # Step 06 — Analytics processing.

        self.log(
            "Processing statistics snapshot."
        )

        analytics_started_at = (
            perf_counter()
        )

        snapshot = self.analytics.create_snapshot(

            user=user,

            repositories=enriched_repositories,

            contribution_history=history,

            end_date=history.end_date,

            repository_coverage=coverage,
        )

        # Step 07 — Snapshot validation.

        if snapshot.repository_coverage != coverage:
            raise GitHubResponseError("Snapshot repository coverage mismatch.")

        if snapshot.contribution_history != history:
            raise GitHubResponseError("Snapshot historical contribution data mismatch.")

        if snapshot.calendar is None:

            raise GitHubResponseError(
                "Contribution calendar is unavailable."
            )

        if snapshot.streak is None:

            raise GitHubResponseError(
                "Contribution streak is unavailable."
            )

        if snapshot.calendar != history.create_display_calendar(self.settings.contribution_days):
            raise GitHubResponseError("Snapshot display calendar mismatch.")

        if snapshot.streak.total_contributions != history.total_contributions:
            raise GitHubResponseError("Snapshot historical streak total mismatch.")

        if datetime.now(timezone.utc).date() != history.end_date:
            raise GitHubResponseError("UTC date changed during analytics. Please retry generation.")

        analytics_elapsed = (

            perf_counter()
            - analytics_started_at
        )

        self.log(

            f"Statistics snapshot created "
            f"in {analytics_elapsed:.2f}s.",

            "SUCCESS",
        )

        elapsed = (
            perf_counter() - started_at
        )

        self.log(

            f"Data retrieval and analytics completed "
            f"in {elapsed:.2f}s.",

            "SUCCESS",
        )

        return snapshot

    # =====================================================
    # 11. Expected Asset Names
    # =====================================================

    def expected_asset_names(self) -> set[str]:

        return {

            f"{asset}-{theme}.svg"

            for theme in self.settings.themes

            for asset in STATISTICS_ASSETS
        }

    # =====================================================
    # 12. Render Statistics
    # =====================================================

    def render_assets(
        self,
        snapshot: StatisticsSnapshot,
    ) -> dict[str, str]:

        started_at = perf_counter()

        assets: dict[str, str] = {}

        self.log(
            "Starting SVG rendering."
        )

        for theme in self.settings.themes:

            theme_started_at = (
                perf_counter()
            )

            self.log(
                f"Rendering {theme} theme."
            )

            renderer = SVGRenderer(theme)

            rendered = renderer.render_all(
                snapshot
            )

            duplicate_names = (

                assets.keys()
                & rendered.keys()
            )

            if duplicate_names:

                raise ValueError(

                    "Duplicate SVG asset names: "

                    f"{sorted(duplicate_names)}"
                )

            assets.update(rendered)

            theme_elapsed = (

                perf_counter()
                - theme_started_at
            )

            self.log(

                f"Rendered {theme} theme | "
                f"Assets: {len(rendered)} | "
                f"Duration: {theme_elapsed:.2f}s",

                "SUCCESS",
            )

        self.validate_assets(assets)

        elapsed = (
            perf_counter() - started_at
        )

        self.log(

            f"SVG rendering completed | "
            f"Assets: {len(assets)} | "
            f"Duration: {elapsed:.2f}s",

            "SUCCESS",
        )

        return assets

    # =====================================================
    # 13. Asset Validation
    # =====================================================

    def validate_assets(
        self,
        assets: dict[str, str],
    ) -> None:

        expected = self.expected_asset_names()

        actual = set(assets)

        if actual != expected:

            missing = expected - actual

            unexpected = actual - expected

            raise ValueError(

                f"Invalid asset collection. "
                f"Missing: {sorted(missing)}. "
                f"Unexpected: {sorted(unexpected)}."
            )

        for filename, svg in assets.items():

            if not svg.strip():

                raise ValueError(
                    f"Empty SVG asset: {filename}"
                )

            SVGRenderer.validate(svg)

            self.log(

                f"Validated {filename}",

                "SUCCESS",
            )

    # =====================================================
    # 14. Publish Assets
    # =====================================================

    def publish_assets(
        self,
        assets: dict[str, str],
    ) -> tuple[Path, ...]:

        started_at = perf_counter()

        self.validate_assets(assets)

        self.settings.ensure_directories()

        output_directory = (

            self.settings.output_directory
        )

        generated_files: list[Path] = []

        self.log(
            "Starting safe local asset publishing."
        )

        with tempfile.TemporaryDirectory(

            prefix=".statistics-staging-",

            dir=output_directory,

        ) as staging_path:

            staging_directory = Path(
                staging_path
            )

            backup_directory = (

                staging_directory / "backup"
            )

            backup_directory.mkdir()

            # ---------------------------------------------
            # Stage and validate every SVG before
            # replacing any existing asset.
            # ---------------------------------------------

            self.log(
                "Staging generated SVG assets."
            )

            for filename, svg in assets.items():

                staged_file = (

                    staging_directory / filename
                )

                staged_file.write_text(

                    svg,

                    encoding="utf-8",

                    newline="\n",
                )

                SVGRenderer.validate(

                    staged_file.read_text(
                        encoding="utf-8"
                    )
                )

            self.log(

                f"Staged {len(assets)} SVG assets.",

                "SUCCESS",
            )

            # ---------------------------------------------
            # Back up the current statistics.
            # ---------------------------------------------

            backup_count = 0

            for filename in assets:

                destination = (

                    output_directory / filename
                )

                if destination.exists():

                    shutil.copy2(

                        destination,

                        backup_directory / filename,
                    )

                    backup_count += 1

            self.log(

                f"Existing assets backed up: "
                f"{backup_count}"
            )

            replaced_files: list[Path] = []

            # ---------------------------------------------
            # Replace staged assets.
            # ---------------------------------------------

            try:

                for filename in sorted(assets):

                    source = (

                        staging_directory / filename
                    )

                    destination = (

                        output_directory / filename
                    )

                    os.replace(

                        source,

                        destination,
                    )

                    replaced_files.append(
                        destination
                    )

                    generated_files.append(
                        destination
                    )

            except Exception:

                self.log(

                    "Asset publishing failed. "
                    "Restoring previously replaced assets.",

                    "ERROR",
                )

                # Restore previously replaced files.

                for destination in reversed(
                    replaced_files
                ):

                    backup = (

                        backup_directory
                        / destination.name
                    )

                    if backup.exists():

                        os.replace(

                            backup,

                            destination,
                        )

                    else:

                        destination.unlink(
                            missing_ok=True
                        )

                self.log(

                    "Asset rollback completed.",

                    "WARNING",
                )

                raise

        for path in generated_files:

            self.log(

                f"Published {path.name}",

                "SUCCESS",
            )

        elapsed = (

            perf_counter() - started_at
        )

        self.log(

            f"Local asset publishing completed | "
            f"Files: {len(generated_files)} | "
            f"Duration: {elapsed:.2f}s",

            "SUCCESS",
        )

        return tuple(
            generated_files
        )

    # =====================================================
    # 15. Generate From Snapshot
    # =====================================================

    def generate_from_snapshot(
        self,
        snapshot: StatisticsSnapshot,
    ) -> GenerationResult:

        started_at = perf_counter()

        if (

            snapshot.user.username.casefold()

            != self.settings.username.casefold()
        ):

            raise ValueError(
                "Snapshot account mismatch."
            )

        assets = self.render_assets(
            snapshot
        )

        generated_files = self.publish_assets(
            assets
        )

        return GenerationResult(

            snapshot=snapshot,

            generated_files=generated_files,

            elapsed_seconds=(

                perf_counter()
                - started_at
            ),
        )

    # =====================================================
    # 16. Full Generation
    # =====================================================

    def generate(self) -> GenerationResult:

        started_at = perf_counter()

        self.log(
            "Starting statistics generation."
        )

        try:

            snapshot = self.fetch_snapshot()

        except Exception:

            self.log(

                "Statistics data retrieval failed. "
                "No SVG assets were replaced.",

                "ERROR",
            )

            raise

        result = self.generate_from_snapshot(
            snapshot
        )

        elapsed = (

            perf_counter() - started_at
        )

        self.log(

            f"Statistics generation completed | "
            f"Files: {result.total_files} | "
            f"Size: {result.total_bytes:,} bytes | "
            f"Duration: {elapsed:.2f}s",

            "SUCCESS",
        )

        return GenerationResult(

            snapshot=result.snapshot,

            generated_files=result.generated_files,

            elapsed_seconds=elapsed,
        )