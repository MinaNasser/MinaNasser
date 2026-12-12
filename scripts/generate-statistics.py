
"""
My Engineering Journey
GitHub Statistics Generator

Application Entry Point.

Author: Mina Nasser Enjilizy
"""

from __future__ import annotations

import argparse
import sys

from dataclasses import replace
from pathlib import Path

from statistics_engine import __version__

from statistics_engine.config import get_settings

from statistics_engine.generator import (
    StatisticsGenerator,
    GenerationResult,
)

from statistics_engine.github_client import (
    GitHubClient,
    GitHubAPIError,
)


# =========================================================
# 01. Application Banner
# =========================================================

def print_banner() -> None:

    print("=" * 60)

    print(" MY ENGINEERING JOURNEY")

    print(
        f" GitHub Statistics Engine V{__version__}"
    )

    print("=" * 60)


# =========================================================
# 02. Command Line Arguments
# =========================================================

def parse_arguments() -> argparse.Namespace:

    parser = argparse.ArgumentParser(

        description=(
            "Generate custom GitHub statistics "
            "SVG assets."
        ),
    )

    parser.add_argument(

        "--username",

        help="GitHub account username.",
    )

    parser.add_argument(

        "--output",

        type=Path,

        help="Custom SVG output directory.",
    )

    parser.add_argument(

        "--check",

        action="store_true",

        help=(
            "Verify GitHub API connectivity "
            "without generating assets."
        ),
    )

    parser.add_argument(

        "--version",

        action="version",

        version=__version__,
    )

    return parser.parse_args()


# =========================================================
# 03. Connection Check
# =========================================================

def check_connection(settings) -> int:

    client = GitHubClient(settings)

    user = client.get_user()

    if (
        user.username.casefold()
        != settings.username.casefold()
    ):

        raise ValueError(
            "GitHub account mismatch."
        )

    limits = client.get_rate_limit()

    resources = limits.get(
        "resources",
        {},
    )

    core = resources.get(
        "core",
        {},
    )

    print()
    print("GITHUB API CONNECTION")
    print("-" * 60)

    print(
        f"Username       : {user.username}"
    )

    print(
        f"Display Name   : {user.display_name}"
    )

    print(
        f"Public Repos   : {user.public_repositories}"
    )

    print(
        f"Followers      : {user.followers}"
    )

    print(
        f"Authenticated  : "
        f"{settings.is_authenticated}"
    )

    print(
        f"REST Remaining : "
        f"{core.get('remaining', 'N/A')}"
    )

    print("REST API       : PASSED")

    if settings.is_authenticated:

        contributions = client.get_contributions()

        if contributions is None:

            raise RuntimeError(
                "GraphQL contribution data unavailable."
            )

        print("GraphQL API    : PASSED")

    else:

        print(
            "GraphQL API    : NOT TESTED "
            "(Token required)"
        )

    print("=" * 60)

    return 0


# =========================================================
# 04. Generation Summary
# =========================================================

def print_summary(
    result: GenerationResult,
) -> None:

    snapshot = result.snapshot

    statistics = snapshot.statistics

    print()
    print("=" * 60)
    print(" GENERATION SUMMARY")
    print("=" * 60)

    print(
        f"Username       : "
        f"{snapshot.user.username}"
    )

    print(
        f"Repositories   : "
        f"{statistics.total_repositories}"
    )

    print(
        f"Total Stars    : "
        f"{statistics.total_stars}"
    )

    print(
        f"Total Forks    : "
        f"{statistics.total_forks}"
    )

    print(
        f"Contributions  : "
        f"{statistics.total_contributions}"
    )

    if snapshot.streak is not None:

        print(
            f"Current Streak : "
            f"{snapshot.streak.current_streak}"
        )

        print(
            f"Longest Streak : "
            f"{snapshot.streak.longest_streak}"
        )

    print(
        f"Generated SVGs : "
        f"{result.total_files}"
    )

    print(
        f"Total Size     : "
        f"{result.total_bytes:,} bytes"
    )

    print(
        f"Elapsed Time   : "
        f"{result.elapsed_seconds:.2f} seconds"
    )

    print()
    print("GENERATED ASSETS")
    print("-" * 60)

    for path in result.generated_files:

        print(
            f"[VALID] {path.name:<30} "
            f"{path.stat().st_size:,} bytes"
        )

    print("=" * 60)

    print(
        "Statistics generation completed successfully."
    )


# =========================================================
# 05. Application Entry Point
# =========================================================

def main() -> int:

    arguments = parse_arguments()

    print_banner()

    try:

        settings = get_settings()

        if arguments.username:

            settings = replace(

                settings,

                username=arguments.username.strip(),
            )

        if arguments.output:

            settings = replace(

                settings,

                output_directory=(
                    arguments.output.resolve()
                ),
            )

        settings.validate()

        print(
            f"Username : {settings.username}"
        )

        print(
            f"Output   : {settings.output_directory}"
        )

        print(
            f"Themes   : {', '.join(settings.themes)}"
        )

        print(
            f"Auth     : {settings.is_authenticated}"
        )

        print()

        if arguments.check:

            return check_connection(settings)

        generator = StatisticsGenerator(
            settings
        )

        result = generator.generate()

        print_summary(result)

        return 0

    except GitHubAPIError as error:

        print(

            f"[API ERROR] {error}",

            file=sys.stderr,
        )

        return 1

    except Exception as error:

        print(

            f"[ERROR] {type(error).__name__}: "
            f"{error}",

            file=sys.stderr,
        )

        return 1

    except KeyboardInterrupt:

        print(

            "\n[WARNING] Generation interrupted.",

            file=sys.stderr,
        )

        return 130


# =========================================================
# 06. Execute Application
# =========================================================

if __name__ == "__main__":

    sys.exit(main())
