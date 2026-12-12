"""
GitHub Statistics Engine CLI.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.0.1

Responsibilities:
- Command-line interface
- Application configuration
- GitHub connection verification
- Statistics generation
- Execution reporting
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
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubConnectionError,
    GitHubServerError,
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
# 06. Configuration Reporting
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

    print(
        f"Calendar Days    : {settings.contribution_days}"
    )

    print(
        f"Max Languages    : {settings.max_languages}"
    )

    print("=" * 70, flush=True)


# =========================================================
# 07. REST API Connection Verification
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

    print("-" * 70, flush=True)


# =========================================================
# 08. Rate Limit Verification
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

        if isinstance(graphql_limit, int):

            print(
                f"GraphQL Limit      : {graphql_limit:,}"
            )

        if isinstance(graphql_remaining, int):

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
# 09. GraphQL Connection Verification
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
# 10. Connection Check Workflow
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
        "REST API     : PASSED"
    )

    print(
        "Rate Limit   : PASSED"
    )

    print(

        "GraphQL API  : "

        + (
            "PASSED"
            if graphql_verified
            else "SKIPPED - TOKEN REQUIRED"
        )
    )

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
# 11. Generation Result Reporting
# =========================================================

def print_generation_result(
    result: GenerationResult,
) -> None:

    print("=" * 70)

    print(
        "STATISTICS GENERATION SUMMARY"
    )

    print("=" * 70)

    print(
        f"Username        : {result.snapshot.user.username}"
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

    print("-" * 70)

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
# 12. Statistics Generation Workflow
# =========================================================

def run_generation(
    settings: Settings,
) -> int:

    generator = StatisticsGenerator(
        settings
    )

    result = generator.generate()

    print_generation_result(
        result
    )

    return ExitCode.SUCCESS


# =========================================================
# 13. Application Entry Point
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

    print_configuration(
        settings
    )

    # -----------------------------------------------------
    # Application Execution
    # -----------------------------------------------------

    try:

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

            str(error),

            "AUTHENTICATION ERROR",
        )

        log_error(

            "Verify GITHUB_TOKEN or STATISTICS_TOKEN.",

            "HINT",
        )

        return ExitCode.AUTHENTICATION_ERROR

    # -----------------------------------------------------
    # Permission Errors
    # -----------------------------------------------------

    except GitHubPermissionError as error:

        log_error(

            str(error),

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

            str(error),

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

            str(error),

            "CONNECTION ERROR",
        )

        return ExitCode.CONNECTION_ERROR

    # -----------------------------------------------------
    # Server Errors
    # -----------------------------------------------------

    except GitHubServerError as error:

        log_error(

            str(error),

            "SERVER ERROR",
        )

        return ExitCode.SERVER_ERROR

    # -----------------------------------------------------
    # Invalid API Responses
    # -----------------------------------------------------

    except GitHubResponseError as error:

        log_error(

            str(error),

            "RESPONSE ERROR",
        )

        return ExitCode.RESPONSE_ERROR

    # -----------------------------------------------------
    # Other GitHub API Errors
    # -----------------------------------------------------

    except GitHubAPIError as error:

        log_error(

            str(error),

            "API ERROR",
        )

        return ExitCode.API_ERROR

    # -----------------------------------------------------
    # File System Errors
    # -----------------------------------------------------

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
# 14. Script Execution
# =========================================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )