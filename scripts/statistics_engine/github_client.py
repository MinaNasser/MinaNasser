
"""
GitHub API Client.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy

Responsibilities:
- GitHub REST API integration
- GitHub GraphQL API integration
- Authentication
- Pagination
- Retry handling
- Public repository filtering
- Contribution data retrieval
"""

from __future__ import annotations

import json
import time

from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

from .config import Settings, USER_AGENT
from .models import GitHubUser, RepositoryStatistics


# =========================================================
# 01. Exceptions
# =========================================================

class GitHubAPIError(RuntimeError):
    """Base GitHub API exception."""


class GitHubAuthenticationError(GitHubAPIError):
    """Authentication failed."""


class GitHubRateLimitError(GitHubAPIError):
    """GitHub API rate limit exceeded."""


class GitHubResponseError(GitHubAPIError):
    """Invalid or unexpected GitHub response."""


# =========================================================
# 02. GraphQL Queries
# =========================================================

CONTRIBUTIONS_QUERY = """
query UserContributions(
    $username: String!,
    $from: DateTime!,
    $to: DateTime!
) {
    user(login: $username) {
        login

        contributionsCollection(
            from: $from,
            to: $to
        ) {
            totalCommitContributions
            totalPullRequestContributions
            totalIssueContributions
            totalPullRequestReviewContributions
            totalRepositoriesWithContributedCommits

            contributionCalendar {
                totalContributions

                weeks {
                    contributionDays {
                        date
                        weekday
                        contributionCount
                        contributionLevel
                    }
                }
            }
        }
    }
}
"""


# =========================================================
# 03. GitHub Client
# =========================================================

class GitHubClient:

    def __init__(self, settings: Settings) -> None:

        self.settings = settings

        self.settings.validate()

    # =====================================================
    # 04. Request Headers
    # =====================================================

    def _headers(self) -> dict[str, str]:

        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": (
                self.settings.api_version
            ),
            "Content-Type": "application/json",
        }

        if self.settings.is_authenticated:

            headers["Authorization"] = (
                f"Bearer {self.settings.token}"
            )

        return headers

    # =====================================================
    # 05. Retry Delay
    # =====================================================

    def _retry_delay(
        self,
        attempt: int,
        headers: Any = None,
    ) -> float:

        if headers:

            retry_after = headers.get(
                "Retry-After"
            )

            if retry_after:

                try:

                    return min(
                        60.0,
                        max(0.0, float(retry_after)),
                    )

                except ValueError:
                    pass

        return min(
            60.0,
            self.settings.retry_delay * (2 ** attempt),
        )

    # =====================================================
    # 06. HTTP Request
    # =====================================================

    def _request(
        self,
        url: str,
        method: str = "GET",
        payload: dict[str, Any] | None = None,
    ) -> Any:

        body = None

        if payload is not None:

            body = json.dumps(
                payload
            ).encode("utf-8")

        attempts = self.settings.max_retries + 1

        for attempt in range(attempts):

            request = Request(
                url=url,
                data=body,
                headers=self._headers(),
                method=method,
            )

            try:

                with urlopen(
                    request,
                    timeout=self.settings.request_timeout,
                ) as response:

                    raw_data = response.read()

                    try:

                        return json.loads(
                            raw_data.decode("utf-8")
                        )

                    except (
                        UnicodeDecodeError,
                        json.JSONDecodeError,
                    ) as error:

                        raise GitHubResponseError(
                            "GitHub returned invalid JSON."
                        ) from error

            except HTTPError as error:

                status = error.code

                remaining = error.headers.get(
                    "X-RateLimit-Remaining"
                )

                retry_after = error.headers.get(
                    "Retry-After"
                )

                if status == 401:

                    raise GitHubAuthenticationError(
                        "GitHub authentication failed."
                    ) from error

                if (
                    status == 429
                    or (
                        status == 403
                        and (
                            remaining == "0"
                            or retry_after is not None
                        )
                    )
                ):

                    if (
                        remaining != "0"
                        and attempt < attempts - 1
                    ):

                        time.sleep(
                            self._retry_delay(
                                attempt,
                                error.headers,
                            )
                        )

                        continue

                    raise GitHubRateLimitError(
                        "GitHub API rate limit exceeded."
                    ) from error

                if status in (
                    500,
                    502,
                    503,
                    504,
                ):

                    if attempt < attempts - 1:

                        time.sleep(
                            self._retry_delay(attempt)
                        )

                        continue

                raise GitHubAPIError(
                    f"GitHub API request failed: HTTP {status}."
                ) from error

            except (
                URLError,
                TimeoutError,
            ) as error:

                if attempt < attempts - 1:

                    time.sleep(
                        self._retry_delay(attempt)
                    )

                    continue

                raise GitHubAPIError(
                    "Unable to connect to GitHub API."
                ) from error

        raise GitHubAPIError(
            "GitHub API request exhausted all attempts."
        )

    # =====================================================
    # 07. REST API
    # =====================================================

    def rest(
        self,
        endpoint: str,
        parameters: dict[str, Any] | None = None,
    ) -> Any:

        url = (
            self.settings.api_url.rstrip("/")
            + "/"
            + endpoint.lstrip("/")
        )

        if parameters:

            url += "?" + urlencode(parameters)

        return self._request(url)

    # =====================================================
    # 08. GraphQL API
    # =====================================================

    def graphql(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        if not self.settings.is_authenticated:

            raise GitHubAuthenticationError(
                "GraphQL requests require a GitHub token."
            )

        payload = {
            "query": query,
            "variables": variables or {},
        }

        response = self._request(
            url=self.settings.graphql_url,
            method="POST",
            payload=payload,
        )

        if not isinstance(response, dict):

            raise GitHubResponseError(
                "Invalid GraphQL response."
            )

        if response.get("errors"):

            raise GitHubResponseError(
                "GitHub GraphQL returned one or more errors."
            )

        data = response.get("data")

        if not isinstance(data, dict):

            raise GitHubResponseError(
                "GraphQL response contains no valid data."
            )

        return data

    # =====================================================
    # 09. REST Pagination
    # =====================================================

    def paginate(
        self,
        endpoint: str,
        parameters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:

        results: list[dict[str, Any]] = []

        page = 1

        while True:

            query = dict(parameters or {})

            query["page"] = page

            query["per_page"] = (
                self.settings.page_size
            )

            response = self.rest(
                endpoint,
                query,
            )

            if not isinstance(response, list):

                raise GitHubResponseError(
                    "Expected a paginated list."
                )

            if any(
                not isinstance(item, dict)
                for item in response
            ):

                raise GitHubResponseError(
                    "Invalid paginated response item."
                )

            results.extend(response)

            if len(response) < self.settings.page_size:

                break

            page += 1

        return results

    # =====================================================
    # 10. User Profile
    # =====================================================

    def get_user(self) -> GitHubUser:

        username = quote(
            self.settings.username,
            safe="",
        )

        data = self.rest(
            f"/users/{username}"
        )

        if not isinstance(data, dict) or not data.get("login"):

            raise GitHubResponseError(
                "Invalid GitHub user response."
            )

        return GitHubUser(

            username=data["login"],

            display_name=(
                data.get("name")
                or data["login"]
            ),

            profile_url=data.get(
                "html_url",
                "",
            ),

            avatar_url=data.get(
                "avatar_url",
                "",
            ),

            followers=int(
                data.get("followers", 0)
            ),

            following=int(
                data.get("following", 0)
            ),

            public_repositories=int(
                data.get("public_repos", 0)
            ),

            created_at=data.get(
                "created_at",
                "",
            ),
        )

    # =====================================================
    # 11. Repository Languages
    # =====================================================

    def get_repository_languages(
        self,
        full_name: str,
    ) -> dict[str, int]:

        repository_path = quote(
            full_name,
            safe="/",
        )

        response = self.rest(
            f"/repos/{repository_path}/languages"
        )

        if not isinstance(response, dict):

            raise GitHubResponseError(
                "Invalid repository languages response."
            )

        return {
            str(language): int(size)

            for language, size in response.items()

            if (
                isinstance(size, int)
                and not isinstance(size, bool)
                and size > 0
            )
        }

    # =====================================================
    # 12. Public Repositories
    # =====================================================

    def get_repositories(
        self,
        include_languages: bool = True,
    ) -> tuple[RepositoryStatistics, ...]:

        username = quote(
            self.settings.username,
            safe="",
        )

        response = self.paginate(

            f"/users/{username}/repos",

            {
                "type": "owner",
                "sort": "full_name",
                "direction": "asc",
            },
        )

        repositories: list[
            RepositoryStatistics
        ] = []

        seen: set[str] = set()

        for item in response:

            full_name = item.get(
                "full_name",
                "",
            )

            owner = item.get("owner") or {}

            if (
                owner.get("login", "").casefold()
                != self.settings.username.casefold()
            ):

                continue

            if not full_name:

                continue

            if full_name.casefold() in seen:

                continue

            is_private = bool(
                item.get("private", False)
            )

            is_fork = bool(
                item.get("fork", False)
            )

            is_archived = bool(
                item.get("archived", False)
            )

            # Never aggregate private repositories.

            if is_private:

                continue

            if (
                self.settings.exclude_forks
                and is_fork
            ):

                continue

            if (
                self.settings.exclude_archived_repositories
                and is_archived
            ):

                continue

            languages: dict[str, int] = {}

            if include_languages:

                languages = (
                    self.get_repository_languages(
                        full_name
                    )
                )

            repositories.append(

                RepositoryStatistics(

                    name=item.get("name", ""),

                    full_name=full_name,

                    stars=int(
                        item.get(
                            "stargazers_count",
                            0,
                        )
                    ),

                    forks=int(
                        item.get(
                            "forks_count",
                            0,
                        )
                    ),

                    is_private=is_private,

                    is_fork=is_fork,

                    is_archived=is_archived,

                    languages=languages,
                )
            )

            seen.add(full_name.casefold())

        return tuple(repositories)

    # =====================================================
    # 13. Contribution Date Range
    # =====================================================

    def get_contribution_range(
        self,
    ) -> tuple[datetime, datetime]:

        end_date = datetime.now(
            timezone.utc
        )

        start_date = (
            end_date
            - timedelta(
                days=self.settings.contribution_days - 1
            )
        ).replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        return start_date, end_date

    # =====================================================
    # 14. Contribution Statistics
    # =====================================================

    def get_contributions(
        self,
    ) -> dict[str, Any] | None:

        if not self.settings.is_authenticated:

            return None

        start_date, end_date = (
            self.get_contribution_range()
        )

        data = self.graphql(

            CONTRIBUTIONS_QUERY,

            {
                "username": self.settings.username,

                "from": start_date.isoformat(),

                "to": end_date.isoformat(),
            },
        )

        user = data.get("user")

        if not isinstance(user, dict):

            raise GitHubResponseError(
                "GitHub user was not found."
            )

        collection = user.get(
            "contributionsCollection"
        )

        if not isinstance(collection, dict):

            raise GitHubResponseError(
                "Contribution collection is unavailable."
            )

        return collection

    # =====================================================
    # 15. Rate Limit Information
    # =====================================================

    def get_rate_limit(
        self,
    ) -> dict[str, Any]:

        response = self.rest(
            "/rate_limit"
        )

        if not isinstance(response, dict):

            raise GitHubResponseError(
                "Invalid rate limit response."
            )

        return response

    # =====================================================
    # 16. Connection Verification
    # =====================================================

    def verify_connection(
        self,
    ) -> bool:

        user = self.get_user()

        return (
            user.username.casefold()
            == self.settings.username.casefold()
        )
