"""
GitHub API Client.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0

Responsibilities:
- GitHub REST API integration
- GitHub GraphQL API integration
- Authentication
- Pagination
- Request throttling
- Retry and exponential backoff
- Primary and secondary rate limit handling
- Safe API error diagnostics
- Structured repository block detection
- Explicit repository exclusion enforcement
- Public repository filtering
- Contribution data retrieval
- Historical contribution windows and complete daily coverage
"""

from __future__ import annotations

import json
import math
import random
import re
import time

from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote, urlsplit
from urllib.request import Request, urlopen

from .config import Settings, USER_AGENT
from .models import (
    GitHubUser, RepositoryStatistics, ContributionDay,
    ContributionQueryWindow, ContributionHistoryCoverage, ContributionHistory,
)


# =========================================================
# 01. Exceptions
# =========================================================

class GitHubAPIError(RuntimeError):
    """Base GitHub API exception."""


class GitHubAuthenticationError(GitHubAPIError):
    """Authentication failed."""


class GitHubPermissionError(GitHubAPIError):
    """The authenticated client lacks required permissions."""


class GitHubRepositoryBlockedError(GitHubPermissionError):
    """GitHub explicitly blocked access to a repository."""

    def __init__(self, message: str, *, reason: str, endpoint: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.endpoint = endpoint


class GitHubRepositoryExcludedError(GitHubAPIError):
    """A direct language request violates the configured exclusion policy."""


class GitHubRateLimitError(GitHubAPIError):
    """GitHub API rate limit exceeded."""


class GitHubResponseError(GitHubAPIError):
    """Invalid or unexpected GitHub response."""


class GitHubConnectionError(GitHubAPIError):
    """GitHub API connection failed."""


class GitHubServerError(GitHubAPIError):
    """GitHub returned a temporary server error."""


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

        self._last_request_started_at: float | None = None

    # =====================================================
    # 04. Logging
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
    # 05. Sensitive Data Protection
    # =====================================================

    def _sanitize(
        self,
        value: Any,
        max_length: int = 1000,
    ) -> str:

        if value is None:

            return ""

        text = str(value)

        # Remove the configured authentication token.

        if self.settings.token:

            text = text.replace(
                self.settings.token,
                "[REDACTED]",
            )

        # Remove recognizable GitHub token formats.

        text = re.sub(
            r"\b(?:gh[pousr]_[A-Za-z0-9_]+"
            r"|github_pat_[A-Za-z0-9_]+)\b",
            "[REDACTED]",
            text,
        )

        # Remove Bearer credentials.

        text = re.sub(
            r"(?i)\bBearer\s+[^\s,;]+",
            "Bearer [REDACTED]",
            text,
        )

        # Prevent multiline log injection.

        text = " ".join(
            text.split()
        )

        return text[:max_length]

    # =====================================================
    # 06. Safe Endpoint Identification
    # =====================================================

    def _safe_endpoint(
        self,
        url: str,
    ) -> str:

        parsed = urlsplit(url)

        # Never include query parameters or credentials.

        return self._sanitize(
            parsed.path or "/"
        )

    # =====================================================
    # 07. Request Headers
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
    # 08. Request Throttling
    # =====================================================

    def _throttle(self) -> None:

        interval = self.settings.request_interval

        if (
            interval > 0
            and self._last_request_started_at is not None
        ):

            elapsed = (
                time.monotonic()
                - self._last_request_started_at
            )

            remaining = interval - elapsed

            if remaining > 0:

                time.sleep(remaining)

        self._last_request_started_at = (
            time.monotonic()
        )

    # =====================================================
    # 09. HTTP Error Response Parsing
    # =====================================================

    @staticmethod
    def _read_error_response(
        error: HTTPError,
    ) -> dict[str, Any]:

        try:

            raw_data = error.read(65_536)

            if not raw_data:

                return {}

            response = json.loads(
                raw_data.decode("utf-8")
            )

            if isinstance(response, dict):

                return response

        except (
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValueError,
        ):

            pass

        return {}

    # =====================================================
    # 10. Numeric Header Parsing
    # =====================================================

    @staticmethod
    def _parse_number(
        value: Any,
    ) -> float | None:

        if value is None:

            return None

        try:

            number = float(value)

        except (
            TypeError,
            ValueError,
            OverflowError,
        ):

            return None

        if not math.isfinite(number):

            return None

        return number

    # =====================================================
    # 11. Retry-After Parsing
    # =====================================================

    def _get_retry_after(
        self,
        headers: Any,
    ) -> float | None:

        if headers is None:

            return None

        value = headers.get(
            "Retry-After"
        )

        if value is None:

            return None

        # Retry-After may contain seconds.

        seconds = self._parse_number(value)

        if seconds is not None:

            return max(0.0, seconds)

        # Retry-After may also contain an HTTP date.

        try:

            retry_at = parsedate_to_datetime(
                str(value)
            )

            if retry_at.tzinfo is None:

                retry_at = retry_at.replace(
                    tzinfo=timezone.utc
                )

            seconds = (
                retry_at
                - datetime.now(timezone.utc)
            ).total_seconds()

            return max(0.0, seconds)

        except (
            TypeError,
            ValueError,
            OverflowError,
        ):

            return None

    # =====================================================
    # 12. Primary Rate Limit Reset
    # =====================================================

    def _get_rate_limit_reset_delay(
        self,
        headers: Any,
    ) -> float | None:

        if headers is None:

            return None

        reset_timestamp = self._parse_number(

            headers.get(
                "X-RateLimit-Reset"
            )
        )

        if reset_timestamp is None:

            return None

        return (

            max(
                0.0,
                reset_timestamp - time.time(),
            )

            + self.settings.rate_limit_reset_buffer
        )

    # =====================================================
    # 13. Rate Limit Classification
    # =====================================================

    def _classify_rate_limit(
        self,
        status: int,
        headers: Any,
        message: str,
    ) -> str | None:

        if status not in (403, 429):

            return None

        remaining = None

        retry_after = None

        if headers is not None:

            remaining = headers.get(
                "X-RateLimit-Remaining"
            )

            retry_after = headers.get(
                "Retry-After"
            )

        normalized_message = (
            message.casefold()
        )

        # Primary rate limit.

        if self._parse_number(remaining) == 0:

            return "primary"

        # Secondary rate limit.

        secondary_indicators = (

            "secondary rate limit",

            "secondary rate limits",

            "abuse detection",

            "abuse rate limit",

            "too many requests",
        )

        if any(

            indicator in normalized_message

            for indicator in secondary_indicators
        ):

            return "secondary"

        # Explicit primary limit response.

        if "api rate limit exceeded" in normalized_message:

            return "primary"

        # HTTP 429 is a rate limit response.

        if status == 429:

            return "secondary"

        # GitHub may include Retry-After with HTTP 403.

        if retry_after is not None:

            return "secondary"

        # Other HTTP 403 responses are treated as
        # permission failures, not rate limits.

        return None

    # =====================================================
    # 14. Exponential Backoff
    # =====================================================

    def _exponential_backoff(
        self,
        attempt: int,
        initial_delay: float,
    ) -> float:

        return initial_delay * (2 ** attempt)

    # =====================================================
    # 15. Retry Delay Calculation
    # =====================================================

    def _retry_delay(
        self,
        attempt: int,
        headers: Any = None,
        rate_limit: str | None = None,
    ) -> float:

        retry_after = self._get_retry_after(
            headers
        )

        if rate_limit == "primary":

            reset_delay = (
                self._get_rate_limit_reset_delay(
                    headers
                )
            )

            available_delays = [

                delay

                for delay in (
                    retry_after,
                    reset_delay,
                )

                if delay is not None
            ]

            if not available_delays:

                raise GitHubRateLimitError(
                    "Primary rate limit exceeded, "
                    "but no valid reset time is available."
                )

            delay = max(available_delays)

        elif rate_limit == "secondary":

            if retry_after is not None:

                delay = retry_after

            else:

                delay = self._exponential_backoff(

                    attempt,

                    self.settings.secondary_rate_limit_delay,
                )

        else:

            delay = self._exponential_backoff(

                attempt,

                self.settings.retry_delay,
            )

            if retry_after is not None:

                delay = max(
                    delay,
                    retry_after,
                )

        # Never retry earlier than the required delay.

        if delay > self.settings.max_retry_delay:

            raise GitHubRateLimitError(

                f"Required retry delay ({delay:.1f}s) "

                "exceeds the configured maximum "

                f"({self.settings.max_retry_delay:.1f}s). "
                "Stopping instead of retrying prematurely."
            )

        # Add positive jitter without exceeding the
        # configured maximum retry delay.

        available_jitter = min(

            self.settings.retry_jitter,

            max(
                0.0,
                self.settings.max_retry_delay - delay,
            ),
        )

        if available_jitter > 0:

            delay += random.uniform(
                0.0,
                available_jitter,
            )

        return delay

    # =====================================================
    # 16. HTTP Error Diagnostics
    # =====================================================

    def _build_error_details(
        self,
        status: int,
        endpoint: str,
        headers: Any,
        message: str,
        documentation_url: str = "",
    ) -> str:

        details = [

            f"HTTP {status}",

            f"endpoint={endpoint}",
        ]

        if message:

            details.append(
                f"message={self._sanitize(message)}"
            )

        diagnostic_headers = {

            "X-GitHub-Request-Id": "request_id",

            "X-RateLimit-Remaining": "rate_remaining",

            "X-RateLimit-Limit": "rate_limit",

            "X-RateLimit-Reset": "rate_reset",

            "X-RateLimit-Resource": "rate_resource",

            "Retry-After": "retry_after",
        }

        if headers is not None:

            for header, label in diagnostic_headers.items():

                value = headers.get(header)

                if value is not None:

                    details.append(

                        f"{label}="
                        f"{self._sanitize(value, 200)}"
                    )

        if documentation_url:

            details.append(

                "documentation="
                f"{self._sanitize(documentation_url, 500)}"
            )

        return " | ".join(details)

    # =====================================================
    # 17. Retry Execution
    # =====================================================

    def _wait_before_retry(
        self,
        attempt: int,
        endpoint: str,
        reason: str,
        headers: Any = None,
        rate_limit: str | None = None,
    ) -> None:

        try:

            delay = self._retry_delay(

                attempt=attempt,

                headers=headers,

                rate_limit=rate_limit,
            )

        except GitHubRateLimitError as error:

            raise GitHubRateLimitError(

                f"{error} | endpoint={endpoint} "
                f"| reason={self._sanitize(reason)}"

            ) from None

        self.log(

            f"Retry {attempt + 1}/"
            f"{self.settings.max_retries} "
            f"in {delay:.2f}s | "
            f"endpoint={endpoint} | "
            f"reason={self._sanitize(reason)}",

            "WARNING",
        )

        time.sleep(delay)

    # =====================================================
    # 18. HTTP Request
    # =====================================================

    def _request(
        self,
        url: str,
        method: str = "GET",
        payload: dict[str, Any] | None = None,
    ) -> Any:

        body = None

        endpoint = self._safe_endpoint(url)

        if payload is not None:

            body = json.dumps(
                payload
            ).encode("utf-8")

        attempts = self.settings.max_retries + 1

        for attempt in range(attempts):

            self._throttle()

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
                    ):

                        raise GitHubResponseError(

                            "GitHub returned invalid JSON. "

                            f"Endpoint: {endpoint}"

                        ) from None

            # ---------------------------------------------
            # HTTP Errors
            # ---------------------------------------------

            except HTTPError as error:

                status = error.code

                headers = error.headers

                try:

                    response_data = (
                        self._read_error_response(error)
                    )

                finally:

                    error.close()

                message = self._sanitize(

                    response_data.get("message")
                    or error.reason
                    or "Unknown GitHub API error."
                )

                documentation_url = self._sanitize(

                    response_data.get(
                        "documentation_url",
                        "",
                    )
                )

                details = self._build_error_details(

                    status=status,

                    endpoint=endpoint,

                    headers=headers,

                    message=message,

                    documentation_url=documentation_url,
                )

                can_retry = (
                    attempt < attempts - 1
                )

                # Authentication failure.

                if status == 401:

                    raise GitHubAuthenticationError(

                        "GitHub authentication failed. "

                        f"{details}"

                    ) from None

                # Explicit policy blocks take precedence over retry heuristics.
                block = response_data.get("block")
                if (
                    status == 403
                    and endpoint.startswith("/repos/")
                    and isinstance(block, dict)
                    and isinstance(block.get("reason"), str)
                    and block["reason"].strip()
                ):
                    reason = self._sanitize(block["reason"], 200)
                    created_at = self._sanitize(block.get("created_at"), 100)
                    block_details = f"{details} | block_reason={reason}"
                    if created_at:
                        block_details += f" | blocked_at={created_at}"
                    raise GitHubRepositoryBlockedError(
                        f"GitHub repository access blocked. {block_details}",
                        reason=reason,
                        endpoint=endpoint,
                    ) from None

                # Rate limit classification.

                rate_limit = self._classify_rate_limit(

                    status=status,

                    headers=headers,

                    message=message,
                )

                if rate_limit is not None:

                    self.log(

                        f"GitHub {rate_limit} rate limit "
                        f"detected. {details}",

                        "WARNING",
                    )

                    if can_retry:

                        self._wait_before_retry(

                            attempt=attempt,

                            endpoint=endpoint,

                            reason=details,

                            headers=headers,

                            rate_limit=rate_limit,
                        )

                        continue

                    raise GitHubRateLimitError(

                        f"GitHub {rate_limit} rate limit "
                        f"exceeded. {details}"

                    ) from None

                # Permission failures are not retried.

                if status == 403:

                    raise GitHubPermissionError(

                        "GitHub API access forbidden. "

                        f"{details}"

                    ) from None

                # Temporary server failures.

                if status in (
                    500,
                    502,
                    503,
                    504,
                ):

                    if can_retry:

                        self._wait_before_retry(

                            attempt=attempt,

                            endpoint=endpoint,

                            reason=details,

                            headers=headers,
                        )

                        continue

                    raise GitHubServerError(

                        "GitHub server request failed "
                        "after all retry attempts. "

                        f"{details}"

                    ) from None

                # Other HTTP failures.

                raise GitHubAPIError(

                    f"GitHub API request failed. {details}"

                ) from None

            # ---------------------------------------------
            # Network Errors
            # ---------------------------------------------

            except (
                URLError,
                TimeoutError,
                ConnectionError,
            ) as error:

                reason = self._sanitize(

                    getattr(
                        error,
                        "reason",
                        error,
                    )
                )

                if attempt < attempts - 1:

                    self._wait_before_retry(

                        attempt=attempt,

                        endpoint=endpoint,

                        reason=reason,
                    )

                    continue

                raise GitHubConnectionError(

                    "Unable to connect to GitHub API "
                    "after all retry attempts. "

                    f"Endpoint: {endpoint}. "

                    f"Reason: {reason}"

                ) from None

        raise GitHubAPIError(

            "GitHub API request exhausted all attempts. "

            f"Endpoint: {endpoint}"
        )

    # =====================================================
    # 19. REST API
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
    # 20. GraphQL Error Diagnostics
    # =====================================================

    def _format_graphql_errors(
        self,
        errors: Any,
    ) -> str:

        if not isinstance(errors, list):

            return self._sanitize(errors)

        messages: list[str] = []

        for error in errors[:10]:

            if not isinstance(error, dict):

                messages.append(
                    self._sanitize(error)
                )

                continue

            message = self._sanitize(

                error.get(
                    "message",
                    "Unknown GraphQL error.",
                )
            )

            extensions = error.get(
                "extensions"
            )

            if not isinstance(extensions, dict):

                extensions = {}

            error_type = (

                error.get("type")

                or extensions.get("type")

                or extensions.get("code")
            )

            if error_type:

                message = (

                    f"[{self._sanitize(error_type, 100)}] "

                    f"{message}"
                )

            path = error.get("path")

            if isinstance(path, list):

                safe_path = ".".join(

                    self._sanitize(part, 100)

                    for part in path
                )

                message += f" | path={safe_path}"

            messages.append(message)

        if len(errors) > 10:

            messages.append(

                f"{len(errors) - 10} additional errors."
            )

        return self._sanitize(

            "; ".join(messages),

            max_length=4000,
        )

    # =====================================================
    # 21. GraphQL API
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

        errors = response.get("errors")

        if errors:

            details = self._format_graphql_errors(
                errors
            )

            raise GitHubResponseError(

                "GitHub GraphQL returned one or more "
                f"errors. {details}"
            )

        data = response.get("data")

        if not isinstance(data, dict):

            raise GitHubResponseError(
                "GraphQL response contains no valid data."
            )

        return data

    # =====================================================
    # 22. REST Pagination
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

                    "Expected a paginated list. "

                    f"Endpoint: {self._sanitize(endpoint)}"
                )

            if any(

                not isinstance(item, dict)

                for item in response
            ):

                raise GitHubResponseError(

                    "Invalid paginated response item. "

                    f"Endpoint: {self._sanitize(endpoint)}"
                )

            results.extend(response)

            if len(response) < self.settings.page_size:

                break

            page += 1

        return results

    # =====================================================
    # 23. User Profile
    # =====================================================

    def get_user(self) -> GitHubUser:

        username = quote(

            self.settings.username,

            safe="",
        )

        data = self.rest(
            f"/users/{username}"
        )

        if (
            not isinstance(data, dict)
            or not data.get("login")
        ):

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
    # 24. Repository Languages
    # =====================================================

    def get_repository_languages(
        self,
        full_name: str,
    ) -> dict[str, int]:

        exclusion_reason = self.settings.get_repository_exclusion_reason(full_name)
        if exclusion_reason is not None:
            raise GitHubRepositoryExcludedError(
                f"Repository explicitly excluded: {self._sanitize(full_name)}"
                f" | reason={self._sanitize(exclusion_reason)}"
            )

        repository_path = quote(

            full_name,

            safe="/",
        )

        response = self.rest(

            f"/repos/{repository_path}/languages"
        )

        if not isinstance(response, dict):

            raise GitHubResponseError(

                "Invalid repository languages response. "

                f"Repository: {self._sanitize(full_name)}"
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
    # 25. Public Repositories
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

            # Only aggregate repositories owned
            # by the configured GitHub account.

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

            # Metadata-only retrieval retains eligible repositories so the
            # generator can account for matched exclusions and coverage.
            if include_languages and self.settings.is_repository_excluded(full_name):
                self.log(
                    f"Repository excluded: {self._sanitize(full_name)}"
                    f" | reason={self._sanitize(self.settings.get_repository_exclusion_reason(full_name))}",
                    "WARNING",
                )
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

                    name=item.get(
                        "name",
                        "",
                    ),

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

            seen.add(
                full_name.casefold()
            )

        return tuple(repositories)

    # =====================================================
    # 26. Contribution Date Range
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
    # 27. Contribution Statistics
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
    # Historical Contribution Analytics
    # =====================================================

    @staticmethod
    def build_contribution_windows(
        start_date: date, end_date: date,
    ) -> tuple[ContributionQueryWindow, ...]:
        """Partition an inclusive period into non-overlapping windows."""
        if start_date > end_date:
            raise ValueError("Invalid contribution period.")
        windows = []
        cursor = start_date
        while cursor <= end_date:
            last = cursor + timedelta(days=min(364, (end_date - cursor).days))
            windows.append(ContributionQueryWindow(cursor, last))
            if last == end_date:
                break
            cursor = last + timedelta(days=1)
        return tuple(windows)

    @staticmethod
    def _contribution_count(value: Any, label: str) -> int:
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise GitHubResponseError(f"Invalid contribution count: {label}.")
        return value

    def get_contribution_window(
        self, window: ContributionQueryWindow, *, as_of: datetime | None = None,
    ) -> dict[str, Any]:
        """Fetch one inclusive UTC date window, never beyond the capture time."""
        now = as_of or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("Capture time must be timezone-aware.")
        now = now.astimezone(timezone.utc)
        start = datetime.combine(window.start_date, datetime.min.time(), timezone.utc)
        end = min(datetime.combine(window.end_date, datetime.max.time(), timezone.utc), now)
        if window.end_date > now.date() or start > end:
            raise ValueError("Contribution window cannot extend into the future.")
        data = self.graphql(CONTRIBUTIONS_QUERY, {
            "username": self.settings.username,
            "from": start.isoformat(),
            "to": end.isoformat(timespec="seconds"),
        })
        user = data.get("user")
        if not isinstance(user, dict) or not isinstance(user.get("login"), str) or user["login"].casefold() != self.settings.username.casefold():
            raise GitHubResponseError("Historical contribution account mismatch.")
        collection = user.get("contributionsCollection")
        if not isinstance(collection, dict):
            raise GitHubResponseError("Historical contribution collection is unavailable.")
        return collection

    def _parse_contribution_window(
        self, window: ContributionQueryWindow, collection: dict[str, Any],
    ) -> tuple[ContributionDay, ...]:
        calendar = collection.get("contributionCalendar")
        if not isinstance(calendar, dict) or not isinstance(calendar.get("weeks"), list):
            raise GitHubResponseError("Invalid historical contribution calendar.")
        levels = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
                  "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
        days = {}
        for week in calendar["weeks"]:
            if not isinstance(week, dict) or not isinstance(week.get("contributionDays"), list):
                raise GitHubResponseError("Invalid contribution week.")
            for item in week["contributionDays"]:
                if not isinstance(item, dict):
                    raise GitHubResponseError("Invalid contribution day.")
                try:
                    day = date.fromisoformat(item["date"])
                except (KeyError, TypeError, ValueError):
                    raise GitHubResponseError("Invalid contribution date.") from None
                # GitHub may return padding days in boundary weeks.
                if not window.start_date <= day <= window.end_date:
                    continue
                if day in days:
                    raise GitHubResponseError("Duplicate historical contribution date.")
                count = self._contribution_count(item.get("contributionCount"), "daily")
                weekday = self._contribution_count(item.get("weekday"), "weekday")
                level = item.get("contributionLevel")
                if weekday != (day.weekday() + 1) % 7 or not isinstance(level, str) or level not in levels:
                    raise GitHubResponseError("Invalid contribution weekday or level.")
                days[day] = ContributionDay(day, count, weekday, levels[level])
        if len(days) != window.total_days:
            raise GitHubResponseError(f"Incomplete contribution window: {window.label}.")
        result = tuple(days[key] for key in sorted(days))
        total = self._contribution_count(calendar.get("totalContributions"), "calendar total")
        if sum(day.count for day in result) != total:
            raise GitHubResponseError(f"Contribution total mismatch: {window.label}.")
        return result

    def get_contribution_history(
        self, user: GitHubUser | None = None, *, end_date: date | None = None,
    ) -> ContributionHistory:
        """Fetch complete GitHub-visible history from actual account creation."""
        if not self.settings.is_authenticated:
            raise GitHubAuthenticationError("Historical contributions require a GitHub token.")
        user = user if user is not None else self.get_user()
        if user.username.casefold() != self.settings.username.casefold():
            raise GitHubResponseError("Historical contribution account mismatch.")
        try:
            created = datetime.fromisoformat(user.created_at.replace("Z", "+00:00"))
            if created.tzinfo is None:
                raise ValueError("Missing timezone")
            start = created.astimezone(timezone.utc).date()
        except (AttributeError, TypeError, ValueError):
            raise GitHubResponseError("Invalid GitHub account creation timestamp.") from None
        now = datetime.now(timezone.utc)
        end = end_date if end_date is not None else now.date()
        if end > now.date() or end < start:
            raise GitHubResponseError("Invalid historical contribution period.")
        windows = self.build_contribution_windows(start, end)
        days = []
        keys = ("totalCommitContributions", "totalPullRequestContributions",
                "totalIssueContributions", "totalPullRequestReviewContributions")
        totals = dict.fromkeys(keys, 0)
        unique_repositories = None
        for index, window in enumerate(windows, 1):
            self.log(f"[{index}/{len(windows)}] Fetching contribution history: {window.label}")
            collection = self.get_contribution_window(window, as_of=now)
            days.extend(self._parse_contribution_window(window, collection))
            for key in keys:
                totals[key] += self._contribution_count(collection.get(key), key)
            if len(windows) == 1:
                unique_repositories = self._contribution_count(
                    collection.get("totalRepositoriesWithContributedCommits"),
                    "contributed repositories",
                )
        coverage = ContributionHistoryCoverage(start, end, windows)
        history = ContributionHistory(
            start_date=start, end_date=end, days=tuple(days), coverage=coverage,
            total_commits=totals[keys[0]], total_pull_requests=totals[keys[1]],
            total_issues=totals[keys[2]], total_reviews=totals[keys[3]],
            contributed_repositories=unique_repositories,
        )
        self.log(f"Historical contribution coverage: {coverage.summary}", "SUCCESS")
        return history

    # =====================================================
    # 28. Rate Limit Information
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
    # 29. Connection Verification
    # =====================================================

    def verify_connection(
        self,
    ) -> bool:

        user = self.get_user()

        return (

            user.username.casefold()

            == self.settings.username.casefold()
        )