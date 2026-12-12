
"""
Statistics Generator.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy

Responsibilities:
- Statistics generation orchestration
- GitHub data retrieval
- Analytics processing
- SVG rendering
- Asset validation
- Safe file publishing
- Generation reporting
"""

from __future__ import annotations

import os
import tempfile

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from .config import (
    Settings,
    STATISTICS_ASSETS,
)

from .github_client import (
    GitHubClient,
    GitHubAuthenticationError,
    GitHubRateLimitError,
)

from .analytics import StatisticsAnalytics

from .models import StatisticsSnapshot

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

        response = self.client.get_rate_limit()

        resources = response.get(
            "resources",
            {},
        )

        core = resources.get(
            "core",
            {},
        )

        remaining = core.get(
            "remaining"
        )

        if not isinstance(remaining, int):

            raise GitHubRateLimitError(
                "Unable to determine API rate limit."
            )

        self.log(
            f"REST API requests remaining: "
            f"{remaining:,}"
        )

        if remaining < required_requests:

            raise GitHubRateLimitError(
                "Insufficient API rate limit. "
                f"Required: {required_requests}, "
                f"remaining: {remaining}."
            )

    # =====================================================
    # 06. Fetch Statistics
    # =====================================================

    def fetch_snapshot(self) -> StatisticsSnapshot:

        self.validate_authentication()

        self.log(
            f"Fetching GitHub user: "
            f"{self.settings.username}"
        )

        user = self.client.get_user()

        if (
            user.username.casefold()
            != self.settings.username.casefold()
        ):

            raise ValueError(
                "GitHub account mismatch."
            )

        self.log(
            f"Connected to @{user.username}",
            "SUCCESS",
        )

        self.log(
            "Fetching public repository metadata."
        )

        repositories = self.client.get_repositories(
            include_languages=False
        )

        self.log(
            f"Eligible repositories: "
            f"{len(repositories)}"
        )

        # Reserve requests for language metadata
        # and a small safety margin.

        required_requests = len(repositories) + 5

        self.validate_rate_limit(
            required_requests
        )

        self.log(
            "Fetching repository language statistics."
        )

        from dataclasses import replace

        enriched_repositories = []

        for index, repository in enumerate(
            repositories,
            start=1,
        ):

            languages = (
                self.client.get_repository_languages(
                    repository.full_name
                )
            )

            enriched_repositories.append(

                replace(
                    repository,
                    languages=languages,
                )
            )

            self.log(
                f"Repository metadata processed: "
                f"{index}/{len(repositories)}"
            )

        self.log(
            "Fetching contribution statistics."
        )

        # Capture the expected calendar end date.
        # Reject a run that crosses UTC midnight
        # during contribution retrieval.

        from datetime import datetime, timezone

        end_date = datetime.now(
            timezone.utc
        ).date()

        contributions = (
            self.client.get_contributions()
        )

        if datetime.now(
            timezone.utc
        ).date() != end_date:

            raise RuntimeError(
                "UTC date changed during contribution "
                "retrieval. Please retry generation."
            )

        if contributions is None:

            raise RuntimeError(
                "Contribution statistics are unavailable."
            )

        self.log(
            "Processing statistics snapshot."
        )

        snapshot = self.analytics.create_snapshot(

            user=user,

            repositories=tuple(
                enriched_repositories
            ),

            contributions=contributions,

            end_date=end_date,
        )

        if snapshot.calendar is None:

            raise RuntimeError(
                "Contribution calendar is unavailable."
            )

        if snapshot.streak is None:

            raise RuntimeError(
                "Contribution streak is unavailable."
            )

        self.log(
            "Statistics snapshot created.",
            "SUCCESS",
        )

        return snapshot

    # =====================================================
    # 07. Expected Asset Names
    # =====================================================

    def expected_asset_names(self) -> set[str]:

        return {

            f"{asset}-{theme}.svg"

            for theme in self.settings.themes

            for asset in STATISTICS_ASSETS
        }

    # =====================================================
    # 08. Render Statistics
    # =====================================================

    def render_assets(
        self,
        snapshot: StatisticsSnapshot,
    ) -> dict[str, str]:

        assets: dict[str, str] = {}

        for theme in self.settings.themes:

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
                    "Duplicate SVG asset names."
                )

            assets.update(rendered)

        self.validate_assets(assets)

        return assets

    # =====================================================
    # 09. Asset Validation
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
    # 10. Publish Assets
    # =====================================================

    def publish_assets(
        self,
        assets: dict[str, str],
    ) -> tuple[Path, ...]:

        self.validate_assets(assets)

        self.settings.ensure_directories()

        output_directory = (
            self.settings.output_directory
        )

        generated_files: list[Path] = []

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

            # Stage and validate every SVG before
            # replacing any existing asset.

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

            # Back up the current statistics.

            import shutil

            for filename in assets:

                destination = (
                    output_directory / filename
                )

                if destination.exists():

                    shutil.copy2(

                        destination,

                        backup_directory / filename,
                    )

            replaced_files: list[Path] = []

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

                raise

        for path in generated_files:

            self.log(
                f"Published {path.name}",
                "SUCCESS",
            )

        return tuple(generated_files)

    # =====================================================
    # 11. Generate From Snapshot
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
                perf_counter() - started_at
            ),
        )

    # =====================================================
    # 12. Full Generation
    # =====================================================

    def generate(self) -> GenerationResult:

        started_at = perf_counter()

        self.log(
            "Starting statistics generation."
        )

        snapshot = self.fetch_snapshot()

        result = self.generate_from_snapshot(
            snapshot
        )

        return GenerationResult(

            snapshot=result.snapshot,

            generated_files=result.generated_files,

            elapsed_seconds=(
                perf_counter() - started_at
            ),
        )
