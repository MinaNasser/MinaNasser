"""
GitHub Statistics Engine CLI.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0

Responsibilities:
- Command-line interface
- Application configuration
- Repository exclusion policy reporting
- GitHub connection verification
- Statistics generation
- Repository coverage reporting
- Historical contribution configuration and coverage reporting
- Execution reporting
- Structured repository block diagnostics
- Exception handling
- Process exit codes
"""

from __future__ import annotations

import argparse
import sys

from dataclasses import replace
from enum import IntEnum
from pathlib import Path

from statistics_engine import (
    __version__,
    __author__,
    __title__,
    __description__,
)

from statistics_engine.config import (
    Settings,
    get_settings,
)

from statistics_engine.github_client import (
    GitHubClient,
    GitHubAPIError,
    GitHubAuthenticationError,
    GitHubPermissionError,
    GitHubRepositoryBlockedError,
    GitHubRepositoryExcludedError,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubConnectionError,
    GitHubServerError,
)

from statistics_engine.models import (
    RepositoryCoverage,
    StatisticsSnapshot,
)

from statistics_engine.generator import (
    GenerationResult,
    StatisticsGenerator,
)


# =========================================================
# 01. Process Exit Codes
# =========================================================

class ExitCode(IntEnum):

    SUCCESS = 0

    GENERAL_ERROR = 1

    CONFIGURATION_ERROR = 2

    AUTHENTICATION_ERROR = 3

    PERMISSION_ERROR = 4

    RATE_LIMIT_ERROR = 5

    CONNECTION_ERROR = 6

    SERVER_ERROR = 7

    RESPONSE_ERROR = 8

    API_ERROR = 9

    FILE_SYSTEM_ERROR = 10

    INTERRUPTED = 130


# =========================================================
# 02. Console Logging
# =========================================================

def log(
    message: str,
    level: str = "INFO",
) -> None:

    print(
        f"[{level}] {message}",
        flush=True,
    )


def log_error(
    message: str,
    level: str = "ERROR",
) -> None:

    print(
        f"[{level}] {message}",
        file=sys.stderr,
        flush=True,
    )


# =========================================================
# 03. Application Banner
# =========================================================

def print_banner() -> None:

    print("=" * 70)

    print(
        __title__.upper()
    )

    print(
        f"{__description__} V{__version__}"
    )

    print(
        f"Author: {__author__}"
    )

    print("=" * 70, flush=True)


# =========================================================
# 04. Command-Line Arguments
# =========================================================

def create_parser() -> argparse.ArgumentParser:

    parser = argparse.ArgumentParser(

        prog="generate-statistics",

        description=(
            "Generate and maintain GitHub profile "
            "statistics SVG assets."
        ),
    )

    parser.add_argument(

        "--username",

        type=str,

        default=None,

        help=(
            "Override the configured GitHub username."
        ),
    )

    parser.add_argument(

        "--output",

        type=Path,

        default=None,

        help=(
            "Override the statistics output directory."
        ),
    )

    parser.add_argument(

        "--check",

        action="store_true",

        help=(
            "Verify GitHub API connectivity "
            "without generating SVG assets."
        ),
    )

    parser.add_argument(

        "--version",

        action="version",

        version=(
            f"{__description__} V{__version__}"
        ),
    )

    return parser


# =========================================================
# 05. Application Settings
# =========================================================

def configure_settings(
    arguments: argparse.Namespace,
) -> Settings:

    settings = get_settings()

    overrides = {}

    if arguments.username is not None:

        overrides["username"] = (
            arguments.username.strip()
        )

    if arguments.output is not None:

        overrides["output_directory"] = (

            arguments.output
            .expanduser()
            .resolve()
        )

    if overrides:

        settings = replace(
            settings,
            **overrides,
        )

    settings.validate()

    return settings


# =========================================================
# 06. Safe Diagnostic Formatting
# =========================================================

def sanitize_diagnostic(
    value: object,
    settings: Settings,
) -> str:
    """
    Format diagnostic values without exposing the
    configured GitHub authentication token.
    """

    message = str(value)

    if settings.token:

        message = message.replace(
            settings.token,
            "[REDACTED]",
        )

    return " ".join(
        message.split()
    )


# =========================================================
# 07. Repository Exclusion Policy Reporting
# =========================================================

def print_repository_exclusion_policy(
    settings: Settings,
) -> None:
    """
    Report configured exclusions.

    Configured exclusions are not necessarily actual
    exclusions. Actual exclusions can only be determined
    after retrieving the eligible repository inventory.
    """

    print("-" * 70)

    print(
        "REPOSITORY EXCLUSION POLICY"
    )

    print("-" * 70)

    print(
        "Policy                : Explicit exclusions only"
    )

    print(
        "Configured Exclusions : "
        f"{settings.excluded_repository_count:,}"
    )

    print(
        "Unknown Access Blocks : Fail generation"
    )

    print(
        "Contribution Scope    : Independent"
    )

    if not settings.has_repository_exclusions:

        print(
            "No repository exclusions configured."
        )

    else:

        print()

        for full_name, reason in sorted(

            settings.excluded_repositories.items(),

            key=lambda item: item[0].casefold(),
        ):

            safe_name = sanitize_diagnostic(
                full_name,
                settings,
            )

            safe_reason = sanitize_diagnostic(
                reason,
                settings,
            )

            owner = full_name.split("/", 1)[0]

            applicable = (
                owner.casefold()
                == settings.username.casefold()
            )

            print(
                f"Repository : {safe_name}"
            )

            print(
                f"Reason     : {safe_reason}"
            )

            print(

                "Scope      : "

                + (
                    "Configured account"
                    if applicable
                    else "Different account"
                )
            )

            print()

    print(
        "Actual exclusions are determined during "
        "repository processing."
    )

    print("-" * 70, flush=True)


# =========================================================
# 08. Configuration Reporting
# =========================================================

def print_configuration(
    settings: Settings,
) -> None:

    print(
        f"Username         : {settings.username}"
    )

    print(
        f"Output           : {settings.output_directory}"
    )

    print(
        f"Themes           : {', '.join(settings.themes)}"
    )

    print(
        f"Auth             : {settings.is_authenticated}"
    )

    print(
        f"Request Timeout  : {settings.request_timeout}s"
    )

    print(
        f"Request Interval : {settings.request_interval}s"
    )

    print(
        f"Maximum Retries  : {settings.max_retries}"
    )

    print(
        f"Retry Delay      : {settings.retry_delay}s"
    )

    print(
        f"Max Retry Delay  : {settings.max_retry_delay}s"
    )

    print(
        "Secondary Delay  : "
        f"{settings.secondary_rate_limit_delay}s"
    )

    print(f"Contribution Mode : {settings.contribution_mode}")
    print(
        "Contribution Start: "
        + (settings.contribution_start_date or "Account creation (dynamic)")
    )
    print(f"Query Window Days : {settings.contribution_query_max_days}")

    print(
        f"Calendar Days    : {settings.contribution_days}"
    )

    print(
        f"Max Languages    : {settings.max_languages}"
    )

    print(
        f"Exclude Forks    : {settings.exclude_forks}"
    )

    print(
        "Exclude Archives : "
        f"{settings.exclude_archived_repositories}"
    )

    print(
        "Exclusions       : "
        f"{settings.excluded_repository_count}"
    )

    print("=" * 70, flush=True)

    print_repository_exclusion_policy(
        settings
    )


# =========================================================
# 09. REST API Connection Verification
# =========================================================

def check_rest_connection(
    client: GitHubClient,
) -> None:

    log(
        "Verifying GitHub REST API connectivity."
    )

    user = client.get_user()

    if (

        user.username.casefold()

        != client.settings.username.casefold()
    ):

        raise GitHubResponseError(
            "GitHub account mismatch."
        )

    log(
        "GitHub REST API connection verified.",
        "SUCCESS",
    )

    print("-" * 70)

    print(
        f"Username            : {user.username}"
    )

    print(
        f"Display Name        : {user.display_name}"
    )

    print(
        f"Public Repositories : {user.public_repositories}"
    )

    print(
        f"Followers           : {user.followers}"
    )

    print(
        f"Following           : {user.following}"
    )

    print(
        f"Account Created     : {user.created_at}"
    )

    resolved_start = client.settings.resolve_contribution_start_date(
        user.created_at
    )
    print(f"Historical Start    : {resolved_start.isoformat()}")

    print("-" * 70, flush=True)


# =========================================================
# 10. Rate Limit Verification
# =========================================================

def check_rate_limit(
    client: GitHubClient,
) -> None:

    log(
        "Checking GitHub API rate limits."
    )

    response = client.get_rate_limit()

    resources = response.get(
        "resources"
    )

    if not isinstance(resources, dict):

        raise GitHubResponseError(
            "Invalid GitHub rate limit response."
        )

    core = resources.get("core")

    if not isinstance(core, dict):

        raise GitHubResponseError(
            "REST API rate limit information is unavailable."
        )

    remaining = core.get("remaining")

    limit = core.get("limit")

    if (

        not isinstance(remaining, int)

        or isinstance(remaining, bool)

        or remaining < 0
    ):

        raise GitHubResponseError(
            "Invalid REST API remaining request count."
        )

    if (

        not isinstance(limit, int)

        or isinstance(limit, bool)

        or limit <= 0
    ):

        raise GitHubResponseError(
            "Invalid REST API request limit."
        )

    print("-" * 70)

    print(
        f"REST API Limit     : {limit:,}"
    )

    print(
        f"REST API Remaining : {remaining:,}"
    )

    graphql = resources.get("graphql")

    if isinstance(graphql, dict):

        graphql_limit = graphql.get("limit")

        graphql_remaining = graphql.get("remaining")

        if (

            isinstance(graphql_limit, int)

            and not isinstance(graphql_limit, bool)

            and graphql_limit > 0
        ):

            print(
                f"GraphQL Limit      : {graphql_limit:,}"
            )

        if (

            isinstance(graphql_remaining, int)

            and not isinstance(graphql_remaining, bool)

            and graphql_remaining >= 0
        ):

            print(
                "GraphQL Remaining  : "
                f"{graphql_remaining:,}"
            )

    print("-" * 70, flush=True)

    if remaining == 0:

        raise GitHubRateLimitError(
            "GitHub REST API rate limit is exhausted."
        )

    log(
        "GitHub API rate limit information verified.",
        "SUCCESS",
    )


# =========================================================
# 11. GraphQL Connection Verification
# =========================================================

def check_graphql_connection(
    client: GitHubClient,
) -> bool:

    if not client.settings.is_authenticated:

        log(

            "GraphQL verification skipped. "
            "No GitHub API token is configured.",

            "WARNING",
        )

        return False

    log(
        "Verifying GitHub GraphQL API connectivity."
    )

    contributions = client.get_contributions()

    if not isinstance(contributions, dict):

        raise GitHubResponseError(
            "Contribution statistics are unavailable."
        )

    calendar = contributions.get(
        "contributionCalendar"
    )

    if not isinstance(calendar, dict):

        raise GitHubResponseError(
            "Contribution calendar is unavailable."
        )

    total_contributions = calendar.get(
        "totalContributions"
    )

    if (

        not isinstance(total_contributions, int)

        or isinstance(total_contributions, bool)

        or total_contributions < 0
    ):

        raise GitHubResponseError(
            "Invalid contribution calendar total."
        )

    weeks = calendar.get("weeks")

    if not isinstance(weeks, list):

        raise GitHubResponseError(
            "Invalid contribution calendar weeks."
        )

    log(

        "GitHub GraphQL contribution query verified.",

        "SUCCESS",
    )

    print("-" * 70)

    print(
        f"Total Contributions : {total_contributions:,}"
    )

    print(
        f"Calendar Weeks      : {len(weeks)}"
    )

    print("-" * 70, flush=True)

    return True


# =========================================================
# 12. Connection Check Workflow
# =========================================================

def run_connection_check(
    settings: Settings,
) -> int:

    log(
        "Starting GitHub API connection verification."
    )

    client = GitHubClient(settings)

    check_rest_connection(client)

    check_rate_limit(client)

    graphql_verified = (
        check_graphql_connection(client)
    )

    print("=" * 70)

    print(
        "CONNECTION VERIFICATION SUMMARY"
    )

    print("=" * 70)

    print(
        "REST API             : PASSED"
    )

    print(
        "Rate Limit           : PASSED"
    )

    print(

        "GraphQL API          : "

        + (
            "PASSED"
            if graphql_verified
            else "SKIPPED - TOKEN REQUIRED"
        )
    )

    print(
        "Exclusion Policy     : CONFIGURATION VALIDATED"
    )

    print(
        "Repository Coverage  : NOT EVALUATED"
    )

    print(
        "Language API Access  : NOT EVALUATED"
    )
    print("Historical Coverage : NOT EVALUATED")

    print("=" * 70, flush=True)

    if graphql_verified:

        log(
            "GitHub API connection verification completed.",
            "SUCCESS",
        )

    else:

        log(

            "Public REST verification completed. "
            "Full generation requires authentication.",

            "WARNING",
        )

    return ExitCode.SUCCESS


# =========================================================
# 13. Repository Coverage Reporting
# =========================================================

def print_repository_coverage(
    coverage: RepositoryCoverage | None,
    settings: Settings | None = None,
) -> None:

    print("-" * 70)

    print(
        "REPOSITORY STATISTICS COVERAGE"
    )

    print("-" * 70)

    if coverage is None:

        log(

            "Repository coverage metadata is unavailable.",

            "WARNING",
        )

        print("-" * 70, flush=True)

        return

    if settings is not None:

        print(
            "Configured Exclusions    : "
            f"{settings.excluded_repository_count:,}"
        )

    print(
        "Eligible Repositories    : "
        f"{coverage.eligible_repositories:,}"
    )

    print(
        "Included Repositories    : "
        f"{coverage.included_repositories:,}"
    )

    print(
        "Actual Exclusions        : "
        f"{coverage.excluded_repository_count:,}"
    )

    print(
        "Accounted Repositories   : "
        f"{coverage.accounted_repository_count:,}"
    )

    print(
        "Unaccounted Repositories : "
        f"{coverage.unaccounted_repository_count:,}"
    )

    print(
        "Repository Coverage      : "
        f"{coverage.formatted_coverage_percentage}"
    )

    print(
        "Exclusion Percentage     : "
        f"{coverage.formatted_exclusion_percentage}"
    )

    print(

        "Complete Accounting      : "

        + (
            "YES"
            if coverage.is_complete
            else "NO"
        )
    )

    print(

        "Full Repository Coverage : "

        + (

            "N/A"

            if not coverage.has_eligible_repositories

            else (
                "YES"
                if coverage.has_full_coverage
                else "NO"
            )
        )
    )

    if coverage.has_exclusions:

        print()

        print(
            "ACTUAL REPOSITORY EXCLUSIONS"
        )

        print("-" * 70)

        for exclusion in coverage.excluded_repositories:

            if settings is not None:

                full_name = sanitize_diagnostic(
                    exclusion.full_name,
                    settings,
                )

                reason = sanitize_diagnostic(
                    exclusion.reason,
                    settings,
                )

            else:

                full_name = exclusion.full_name

                reason = exclusion.reason

            print(
                f"Repository : {full_name}"
            )

            print(
                f"Reason     : {reason}"
            )

            print()

    else:

        print()

        print(
            "No eligible repositories were explicitly excluded."
        )

    # -----------------------------------------------------
    # Configured Exclusions Not Applied
    # -----------------------------------------------------

    if settings is not None:

        unmatched = [

            full_name

            for full_name
            in settings.excluded_repositories

            if not coverage.is_repository_excluded(
                full_name
            )
        ]

        print(
            "Unmatched Configured Exclusions: "
            f"{len(unmatched):,}"
        )

        for full_name in sorted(
            unmatched,
            key=str.casefold,
        ):

            print(

                "  - "

                + sanitize_diagnostic(
                    full_name,
                    settings,
                )
            )

    print("-" * 70)

    print(
        "Coverage measures repository counts, "
        "not source code bytes."
    )

    print(
        "Contribution metrics remain independent "
        "of repository exclusions."
    )

    print("-" * 70, flush=True)


# =========================================================
# 14. Generation Result Reporting
# =========================================================

def print_contribution_history(snapshot: StatisticsSnapshot) -> None:
    """Report historical metrics separately from the recent display calendar."""
    print("-" * 70)
    print("HISTORICAL CONTRIBUTION COVERAGE")
    print("-" * 70)
    history = snapshot.contribution_history
    print(f"Account Created          : {snapshot.user.created_at}")
    if history is None:
        log("Historical contribution metadata is unavailable.", "WARNING")
        print("-" * 70, flush=True)
        return

    coverage = history.coverage
    print(f"Historical Start         : {history.start_date.isoformat()}")
    print(f"Historical End           : {history.end_date.isoformat()}")
    print(f"Historical Days          : {history.total_days:,}")
    print(f"Covered Days             : {coverage.covered_days:,}")
    print(f"Query Windows            : {coverage.total_windows:,}")
    print(f"Historical Coverage      : {coverage.coverage_percentage:.2f}%")
    print(f"Complete History         : {'YES' if coverage.is_complete else 'NO'}")
    print(f"Total Contributions      : {history.total_contributions:,}")
    print(f"Total Commits            : {history.total_commits:,}")
    print(f"Total Pull Requests      : {history.total_pull_requests:,}")
    print(f"Total Issues             : {history.total_issues:,}")
    print(f"Total Reviews            : {history.total_reviews:,}")
    print(f"Active Days              : {history.active_days:,}")
    repositories = history.contributed_repositories
    print("Contributed Repositories : " + (
        f"{repositories:,}" if repositories is not None else "N/A (not deduplicated)"
    ))
    if snapshot.streak is not None:
        print(f"Current Streak           : {snapshot.streak.current_streak:,} days")
        print(f"Longest Streak           : {snapshot.streak.longest_streak:,} days")
    print("Coverage refers to retrieved dates, not hidden or inaccessible activity.")
    print("-" * 70)
    if snapshot.calendar is not None:
        calendar = snapshot.calendar
        print("RECENT ACTIVITY DISPLAY")
        print(f"Display Start            : {calendar.start_date.isoformat()}")
        print(f"Display End              : {calendar.end_date.isoformat()}")
        print(f"Display Days             : {calendar.total_days:,}")
        print(f"Display Contributions    : {calendar.total_contributions:,}")
    print("-" * 70, flush=True)


def print_generation_result(
    result: GenerationResult,
    settings: Settings | None = None,
) -> None:

    snapshot = result.snapshot

    print("=" * 70)

    print(
        "STATISTICS GENERATION SUMMARY"
    )

    print("=" * 70)

    print(
        f"Username        : {snapshot.user.username}"
    )

    print(
        f"Engine Version  : {__version__}"
    )

    print(
        f"Generated Files : {result.total_files}"
    )

    print(
        f"Total Size      : {result.total_bytes:,} bytes"
    )

    print(
        f"Execution Time  : {result.elapsed_seconds:.2f}s"
    )

    print(
        f"Generated At    : {snapshot.generated_timestamp}"
    )

    # -----------------------------------------------------
    # Repository Coverage
    # -----------------------------------------------------

    print_repository_coverage(

        coverage=snapshot.repository_coverage,

        settings=settings,
    )

    print_contribution_history(snapshot)

    # -----------------------------------------------------
    # Statistics Scope
    # -----------------------------------------------------

    print(
        "STATISTICS DATA SCOPE"
    )

    print("-" * 70)

    print(
        snapshot.data_scope
    )

    print("-" * 70)

    # -----------------------------------------------------
    # Generated Assets
    # -----------------------------------------------------

    print(
        "GENERATED ASSETS"
    )

    print("-" * 70)

    for path in result.generated_files:

        print(

            f"{path.name:<35} "

            f"{path.stat().st_size:>10,} bytes"
        )

    print("=" * 70, flush=True)

    log(

        "All statistics assets generated successfully.",

        "SUCCESS",
    )


# =========================================================
# 15. Statistics Generation Workflow
# =========================================================

def run_generation(
    settings: Settings,
) -> int:

    generator = StatisticsGenerator(
        settings
    )

    result = generator.generate()

    print_generation_result(

        result=result,

        settings=settings,
    )

    return ExitCode.SUCCESS


# =========================================================
# 16. Application Entry Point
# =========================================================

def main(
    argv: list[str] | None = None,
) -> int:

    parser = create_parser()

    arguments = parser.parse_args(argv)

    print_banner()

    # -----------------------------------------------------
    # Configuration
    # -----------------------------------------------------

    try:

        settings = configure_settings(
            arguments
        )

    except (ValueError, TypeError) as error:

        log_error(

            str(error),

            "CONFIGURATION ERROR",
        )

        return ExitCode.CONFIGURATION_ERROR

    except OSError:

        log_error(

            "Unable to resolve application paths.",

            "FILE SYSTEM ERROR",
        )

        return ExitCode.FILE_SYSTEM_ERROR

    except KeyboardInterrupt:

        log_error(

            "Execution interrupted by the user.",

            "INTERRUPTED",
        )

        return ExitCode.INTERRUPTED

    # -----------------------------------------------------
    # Application Execution
    # -----------------------------------------------------

    try:

        print_configuration(
            settings
        )

        if arguments.check:

            return run_connection_check(
                settings
            )

        return run_generation(
            settings
        )

    # -----------------------------------------------------
    # Authentication Errors
    # -----------------------------------------------------

    except GitHubAuthenticationError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "AUTHENTICATION ERROR",
        )

        log_error(

            "Verify GITHUB_TOKEN or STATISTICS_TOKEN.",

            "HINT",
        )

        return ExitCode.AUTHENTICATION_ERROR

    # -----------------------------------------------------
    # Explicit Repository Exclusion Errors
    # -----------------------------------------------------

    except GitHubRepositoryExcludedError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "REPOSITORY EXCLUSION ERROR",
        )

        log_error(

            "An explicitly excluded repository reached "
            "the repository language retrieval stage.",

            "HINT",
        )

        log_error(

            "Verify that the repository exclusion policy "
            "is applied before language enrichment.",

            "HINT",
        )

        return ExitCode.CONFIGURATION_ERROR

    # -----------------------------------------------------
    # GitHub Repository Access Blocks
    # -----------------------------------------------------

    except GitHubRepositoryBlockedError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "REPOSITORY BLOCK ERROR",
        )

        log_error(

            "Block reason: "

            + sanitize_diagnostic(
                error.reason,
                settings,
            ),

            "DIAGNOSTIC",
        )

        log_error(

            "GitHub explicitly blocked access "
            "to the requested repository.",

            "HINT",
        )

        log_error(

            "Review the repository access restriction "
            "before changing the exclusion policy.",

            "HINT",
        )

        log_error(

            "Unexpected repository blocks are not "
            "automatically excluded.",

            "HINT",
        )

        log_error(

            "Incomplete repository statistics "
            "will not be published.",

            "ERROR",
        )

        return ExitCode.PERMISSION_ERROR

    # -----------------------------------------------------
    # Permission Errors
    # -----------------------------------------------------

    except GitHubPermissionError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "PERMISSION ERROR",
        )

        log_error(

            "Verify the token's access to the failing "
            "GitHub API resource.",

            "HINT",
        )

        return ExitCode.PERMISSION_ERROR

    # -----------------------------------------------------
    # Rate Limit Errors
    # -----------------------------------------------------

    except GitHubRateLimitError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "RATE LIMIT ERROR",
        )

        log_error(

            "Review the rate limit reset time "
            "before retrying.",

            "HINT",
        )

        return ExitCode.RATE_LIMIT_ERROR

    # -----------------------------------------------------
    # Connection Errors
    # -----------------------------------------------------

    except GitHubConnectionError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "CONNECTION ERROR",
        )

        return ExitCode.CONNECTION_ERROR

    # -----------------------------------------------------
    # Server Errors
    # -----------------------------------------------------

    except GitHubServerError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "SERVER ERROR",
        )

        return ExitCode.SERVER_ERROR

    # -----------------------------------------------------
    # Invalid API Responses
    # -----------------------------------------------------

    except GitHubResponseError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "RESPONSE ERROR",
        )

        return ExitCode.RESPONSE_ERROR

    # -----------------------------------------------------
    # Other GitHub API Errors
    # -----------------------------------------------------

    except GitHubAPIError as error:

        log_error(

            sanitize_diagnostic(error, settings),

            "API ERROR",
        )

        return ExitCode.API_ERROR

    # -----------------------------------------------------
    # File System Errors
    # -----------------------------------------------------

    except ValueError as error:

        log_error(sanitize_diagnostic(error, settings), "VALIDATION ERROR")
        return ExitCode.RESPONSE_ERROR

    except OSError:

        log_error(

            "A file system operation failed. "
            "Check output directory permissions "
            "and available disk space.",

            "FILE SYSTEM ERROR",
        )

        return ExitCode.FILE_SYSTEM_ERROR

    # -----------------------------------------------------
    # User Interruption
    # -----------------------------------------------------

    except KeyboardInterrupt:

        log_error(

            "Execution interrupted by the user.",

            "INTERRUPTED",
        )

        return ExitCode.INTERRUPTED

    # -----------------------------------------------------
    # Unexpected Errors
    # -----------------------------------------------------

    except Exception as error:

        # Avoid printing arbitrary exception payloads
        # that may contain sensitive information.

        log_error(

            "Unexpected application failure. "

            f"Exception type: {type(error).__name__}",

            "APPLICATION ERROR",
        )

        return ExitCode.GENERAL_ERROR


# =========================================================
# 17. Script Execution
# =========================================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )