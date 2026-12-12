"""
GitHub API Client — Automated Regression Tests.

Project: My Engineering Journey
Author: Mina Nasser Enjilizy
Version: 1.1.0

Responsibilities:
- REST API testing
- GraphQL API testing
- Authentication testing
- Permission error testing
- Primary rate limit testing
- Secondary rate limit testing
- Retry policy testing
- Request throttling testing
- Network failure testing
- Response validation testing
- Sensitive data protection
- Repository statistics integrity
- Explicit repository exclusions
- Structured repository access blocks
- Repository coverage and aggregation

Run:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import sys
import unittest

from contextlib import redirect_stdout
from dataclasses import replace
from datetime import date, datetime, timezone, timedelta
from email.message import Message
from email.utils import format_datetime
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError


# =========================================================
# 01. Project Configuration
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SCRIPTS_DIRECTORY = PROJECT_ROOT / "scripts"

if str(SCRIPTS_DIRECTORY) not in sys.path:

    sys.path.insert(
        0,
        str(SCRIPTS_DIRECTORY),
    )


# =========================================================
# 02. Statistics Engine Imports
# =========================================================

from statistics_engine.config import Settings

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

from statistics_engine.generator import StatisticsGenerator

from statistics_engine.models import GitHubUser, RepositoryStatistics, ContributionQueryWindow
from statistics_engine.analytics import StatisticsAnalytics


# =========================================================
# 03. Test Constants
# =========================================================

CLIENT_MODULE = "statistics_engine.github_client"

TEST_USERNAME = "MinaNasser"

TEST_TOKEN = "github_pat_fake_regression_test_token"

TEST_ENDPOINT = "/users/MinaNasser"

TEST_URL = (
    "https://api.github.com"
    + TEST_ENDPOINT
)

TEST_REPOSITORY = "MinaNasser/example-repository"

TEST_REPOSITORY_ENDPOINT = (
    f"/repos/{TEST_REPOSITORY}/languages"
)

TEST_REPOSITORY_URL = (
    "https://api.github.com"
    + TEST_REPOSITORY_ENDPOINT
)


# =========================================================
# 04. Mock Response Factory
# =========================================================

def create_json_response(
    payload,
) -> MagicMock:

    response = MagicMock()

    response.read.return_value = (

        json.dumps(payload)
        .encode("utf-8")
    )

    response.__enter__.return_value = response

    response.__exit__.return_value = False

    return response


def create_raw_response(
    payload: bytes,
) -> MagicMock:

    response = MagicMock()

    response.read.return_value = payload

    response.__enter__.return_value = response

    response.__exit__.return_value = False

    return response


def create_http_error(
    status: int,
    message: str,
    headers: dict[str, str] | None = None,
    url: str = TEST_URL,
    block: dict | None = None,
) -> HTTPError:

    response_headers = Message()

    for name, value in (headers or {}).items():

        response_headers[name] = value

    payload = {

        "message": message,

        "documentation_url": (
            "https://docs.github.com/rest"
        ),
    }

    if block is not None:
        payload["block"] = block

    body = io.BytesIO(

        json.dumps(payload)
        .encode("utf-8")
    )

    return HTTPError(

        url=url,

        code=status,

        msg=message,

        hdrs=response_headers,

        fp=body,
    )


# =========================================================
# 05. Base Test Case
# =========================================================

class GitHubClientTestCase(unittest.TestCase):

    def setUp(self) -> None:

        self.settings = Settings(

            username=TEST_USERNAME,

            token=TEST_TOKEN,

            request_interval=0.0,

            max_retries=3,

            retry_delay=2.0,

            max_retry_delay=120.0,

            secondary_rate_limit_delay=60.0,

            retry_jitter=0.0,

            rate_limit_reset_buffer=2.0,
        )

        self.client = GitHubClient(
            self.settings
        )

        # Prevent all real HTTP requests.

        self.urlopen_patcher = patch(

            f"{CLIENT_MODULE}.urlopen"
        )

        self.mock_urlopen = (

            self.urlopen_patcher.start()
        )

        self.addCleanup(
            self.urlopen_patcher.stop
        )

        # Prevent actual retry waiting.

        self.sleep_patcher = patch(

            f"{CLIENT_MODULE}.time.sleep"
        )

        self.mock_sleep = (

            self.sleep_patcher.start()
        )

        self.addCleanup(
            self.sleep_patcher.stop
        )

        # Capture console logs.

        self.console_output = io.StringIO()

        self.stdout_redirect = redirect_stdout(

            self.console_output
        )

        self.stdout_redirect.__enter__()

        self.addCleanup(

            self.stdout_redirect.__exit__,

            None,

            None,

            None,
        )

    def get_logs(self) -> str:

        return self.console_output.getvalue()

    def get_sleep_delays(self) -> list[float]:

        return [

            call.args[0]

            for call in self.mock_sleep.call_args_list
        ]


# =========================================================
# 06. Exception Hierarchy Tests
# =========================================================

class ExceptionHierarchyTests(
    GitHubClientTestCase
):

    def test_all_api_exceptions_inherit_base_error(
        self,
    ):

        exceptions = (

            GitHubAuthenticationError,

            GitHubPermissionError,
            GitHubRepositoryBlockedError,
            GitHubRepositoryExcludedError,

            GitHubRateLimitError,

            GitHubResponseError,

            GitHubConnectionError,

            GitHubServerError,
        )

        for exception in exceptions:

            with self.subTest(
                exception=exception.__name__
            ):

                self.assertTrue(

                    issubclass(
                        exception,
                        GitHubAPIError,
                    )
                )


# =========================================================
# 07. REST API Tests
# =========================================================

class RestApiTests(GitHubClientTestCase):

    def test_successful_rest_request(self):

        payload = {

            "login": TEST_USERNAME,

            "followers": 20,
        }

        self.mock_urlopen.return_value = (

            create_json_response(payload)
        )

        result = self.client.rest(
            TEST_ENDPOINT
        )

        self.assertEqual(
            result,
            payload,
        )

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()

    def test_rest_request_contains_authentication(
        self,
    ):

        self.mock_urlopen.return_value = (

            create_json_response({})
        )

        self.client.rest(TEST_ENDPOINT)

        request = (

            self.mock_urlopen.call_args.args[0]
        )

        self.assertEqual(

            request.get_header("Authorization"),

            f"Bearer {TEST_TOKEN}",
        )

        self.assertEqual(

            request.get_method(),

            "GET",
        )

    def test_unauthenticated_rest_request(self):

        client = GitHubClient(

            replace(
                self.settings,
                token="",
            )
        )

        self.mock_urlopen.return_value = (

            create_json_response({})
        )

        client.rest(TEST_ENDPOINT)

        request = (

            self.mock_urlopen.call_args.args[0]
        )

        self.assertIsNone(

            request.get_header("Authorization")
        )

    def test_rest_query_parameters(self):

        self.mock_urlopen.return_value = (

            create_json_response([])
        )

        self.client.rest(

            "/users/MinaNasser/repos",

            {

                "page": 1,

                "per_page": 100,
            },
        )

        request = (

            self.mock_urlopen.call_args.args[0]
        )

        self.assertIn(

            "page=1",

            request.full_url,
        )

        self.assertIn(

            "per_page=100",

            request.full_url,
        )

    def test_rest_pagination(self):

        client = GitHubClient(

            replace(
                self.settings,
                page_size=2,
            )
        )

        self.mock_urlopen.side_effect = [

            create_json_response([

                {"id": 1},

                {"id": 2},
            ]),

            create_json_response([

                {"id": 3},
            ]),
        ]

        result = client.paginate(

            "/users/MinaNasser/repos"
        )

        self.assertEqual(

            result,

            [

                {"id": 1},

                {"id": 2},

                {"id": 3},
            ],
        )

        self.assertEqual(

            self.mock_urlopen.call_count,

            2,
        )

    def test_invalid_paginated_response(self):

        self.mock_urlopen.return_value = (

            create_json_response({

                "unexpected": True,
            })
        )

        with self.assertRaises(
            GitHubResponseError
        ):

            self.client.paginate(
                "/users/MinaNasser/repos"
            )


# =========================================================
# 08. Authentication Tests
# =========================================================

class AuthenticationTests(
    GitHubClientTestCase
):

    def test_http_401_raises_authentication_error(
        self,
    ):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=401,

                message="Bad credentials",
            )
        )

        with self.assertRaises(
            GitHubAuthenticationError
        ) as context:

            self.client.rest(TEST_ENDPOINT)

        self.assertIn(

            "HTTP 401",

            str(context.exception),
        )

        self.assertIn(

            "Bad credentials",

            str(context.exception),
        )

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()

    def test_graphql_requires_authentication(self):

        client = GitHubClient(

            replace(
                self.settings,
                token="",
            )
        )

        with self.assertRaises(
            GitHubAuthenticationError
        ):

            client.graphql(

                "query { viewer { login } }"
            )

        self.mock_urlopen.assert_not_called()

    def test_contributions_without_token(self):

        client = GitHubClient(

            replace(
                self.settings,
                token="",
            )
        )

        result = client.get_contributions()

        self.assertIsNone(result)

        self.mock_urlopen.assert_not_called()


# =========================================================
# 09. Permission Error Tests
# =========================================================

class PermissionErrorTests(
    GitHubClientTestCase
):

    def test_http_403_permission_error_is_not_retried(
        self,
    ):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=403,

                message=(
                    "Resource not accessible "
                    "by integration"
                ),

                headers={

                    "X-RateLimit-Remaining": "4900",

                    "X-GitHub-Request-Id": (
                        "TEST-REQUEST-123"
                    ),
                },
            )
        )

        with self.assertRaises(
            GitHubPermissionError
        ) as context:

            self.client.rest(TEST_ENDPOINT)

        error = str(context.exception)

        self.assertIn(
            "HTTP 403",
            error,
        )

        self.assertIn(
            "Resource not accessible",
            error,
        )

        self.assertIn(
            "TEST-REQUEST-123",
            error,
        )

        self.assertIn(
            "rate_remaining=4900",
            error,
        )

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()

    def test_http_403_contains_failing_repository(
        self,
    ):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=403,

                message="Forbidden",

                url=TEST_REPOSITORY_URL,
            )
        )

        with self.assertRaises(
            GitHubPermissionError
        ) as context:

            self.client.get_repository_languages(
                TEST_REPOSITORY
            )

        self.assertIn(

            TEST_REPOSITORY_ENDPOINT,

            str(context.exception),
        )

        self.mock_sleep.assert_not_called()


# =========================================================
# 10. Primary Rate Limit Tests
# =========================================================

class PrimaryRateLimitTests(
    GitHubClientTestCase
):

    def test_primary_rate_limit_waits_until_reset(
        self,
    ):

        current_timestamp = 1_800_000_000

        reset_timestamp = (

            current_timestamp + 30
        )

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=403,

                message="API rate limit exceeded",

                headers={

                    "X-RateLimit-Remaining": "0",

                    "X-RateLimit-Reset": str(
                        reset_timestamp
                    ),
                },
            ),

            create_json_response({

                "login": TEST_USERNAME,
            }),
        ]

        with patch(

            f"{CLIENT_MODULE}.time.time",

            return_value=current_timestamp,
        ):

            result = self.client.rest(
                TEST_ENDPOINT
            )

        self.assertEqual(

            result["login"],

            TEST_USERNAME,
        )

        self.assertEqual(

            self.get_sleep_delays(),

            [32.0],
        )

        self.assertEqual(

            self.mock_urlopen.call_count,

            2,
        )

    def test_primary_rate_limit_respects_longer_retry_after(
        self,
    ):

        current_timestamp = 1_800_000_000

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=403,

                message="API rate limit exceeded",

                headers={

                    "X-RateLimit-Remaining": "0",

                    "X-RateLimit-Reset": str(
                        current_timestamp + 20
                    ),

                    "Retry-After": "40",
                },
            ),

            create_json_response({}),
        ]

        with patch(

            f"{CLIENT_MODULE}.time.time",

            return_value=current_timestamp,
        ):

            self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [40.0],
        )

    def test_primary_rate_limit_without_reset_fails(
        self,
    ):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=403,

                message="API rate limit exceeded",

                headers={

                    "X-RateLimit-Remaining": "0",
                },
            )
        )

        with self.assertRaises(
            GitHubRateLimitError
        ):

            self.client.rest(TEST_ENDPOINT)

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()

    def test_primary_reset_exceeding_maximum_wait_fails(
        self,
    ):

        current_timestamp = 1_800_000_000

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=403,

                message="API rate limit exceeded",

                headers={

                    "X-RateLimit-Remaining": "0",

                    "X-RateLimit-Reset": str(

                        current_timestamp + 600
                    ),
                },
            )
        )

        with patch(

            f"{CLIENT_MODULE}.time.time",

            return_value=current_timestamp,
        ):

            with self.assertRaises(
                GitHubRateLimitError
            ) as context:

                self.client.rest(TEST_ENDPOINT)

        self.assertIn(

            "exceeds the configured maximum",

            str(context.exception),
        )

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()


# =========================================================
# 11. Secondary Rate Limit Tests
# =========================================================

class SecondaryRateLimitTests(
    GitHubClientTestCase
):

    def test_secondary_rate_limit_with_retry_after(
        self,
    ):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=403,

                message=(
                    "You have exceeded "
                    "a secondary rate limit."
                ),

                headers={

                    "X-RateLimit-Remaining": "4900",

                    "Retry-After": "15",
                },
            ),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [15.0],
        )

        self.assertEqual(

            self.mock_urlopen.call_count,

            2,
        )

    def test_secondary_rate_limit_without_retry_after(
        self,
    ):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=403,

                message=(
                    "You have exceeded "
                    "a secondary rate limit."
                ),

                headers={

                    "X-RateLimit-Remaining": "4900",
                },
            ),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [60.0],
        )

    def test_secondary_rate_limit_exponential_backoff(
        self,
    ):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=403,

                message="Secondary rate limit exceeded",
            ),

            create_http_error(

                status=403,

                message="Secondary rate limit exceeded",
            ),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [60.0, 120.0],
        )

        self.assertEqual(

            self.mock_urlopen.call_count,

            3,
        )

    def test_secondary_rate_limit_stops_at_maximum_delay(
        self,
    ):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=403,

                message="Secondary rate limit exceeded",
            )

            for _ in range(4)
        ]

        with self.assertRaises(
            GitHubRateLimitError
        ):

            self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [60.0, 120.0],
        )

        self.assertEqual(

            self.mock_urlopen.call_count,

            3,
        )

    def test_retry_after_exceeding_maximum_wait(
        self,
    ):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=403,

                message="Secondary rate limit exceeded",

                headers={

                    "Retry-After": "300",
                },
            )
        )

        with self.assertRaises(
            GitHubRateLimitError
        ):

            self.client.rest(TEST_ENDPOINT)

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()

    def test_http_429_is_retried(self):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=429,

                message="Too many requests",

                headers={

                    "Retry-After": "10",
                },
            ),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [10.0],
        )

    def test_http_429_without_retry_after(self):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=429,

                message="Too many requests",
            ),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [60.0],
        )

    def test_rate_limit_retry_exhaustion(self):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=429,

                message="Too many requests",

                headers={

                    "Retry-After": "5",
                },
            )

            for _ in range(4)
        ]

        with self.assertRaises(
            GitHubRateLimitError
        ):

            self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.mock_urlopen.call_count,

            4,
        )

        self.assertEqual(

            self.get_sleep_delays(),

            [5.0, 5.0, 5.0],
        )


# =========================================================
# 12. Retry-After Parsing Tests
# =========================================================

class RetryAfterTests(
    GitHubClientTestCase
):

    def test_numeric_retry_after(self):

        delay = self.client._get_retry_after({

            "Retry-After": "30",
        })

        self.assertEqual(
            delay,
            30.0,
        )

    def test_http_date_retry_after(self):

        retry_at = (

            datetime.now(timezone.utc)

            + timedelta(seconds=60)
        )

        delay = self.client._get_retry_after({

            "Retry-After": format_datetime(

                retry_at,

                usegmt=True,
            ),
        })

        self.assertIsNotNone(delay)

        self.assertGreater(
            delay,
            0,
        )

        self.assertLessEqual(
            delay,
            60,
        )

    def test_invalid_retry_after(self):

        delay = self.client._get_retry_after({

            "Retry-After": "invalid",
        })

        self.assertIsNone(delay)

    def test_missing_retry_after(self):

        delay = self.client._get_retry_after({})

        self.assertIsNone(delay)


# =========================================================
# 13. Server Error Tests
# =========================================================

class ServerErrorTests(
    GitHubClientTestCase
):

    def test_temporary_server_errors_are_retried(
        self,
    ):

        for status in (

            500,

            502,

            503,

            504,
        ):

            with self.subTest(status=status):

                self.mock_urlopen.reset_mock()

                self.mock_sleep.reset_mock()

                self.mock_urlopen.side_effect = [

                    create_http_error(

                        status=status,

                        message="Temporary server error",
                    ),

                    create_json_response({

                        "success": True,
                    }),
                ]

                result = self.client.rest(
                    TEST_ENDPOINT
                )

                self.assertTrue(
                    result["success"]
                )

                self.assertEqual(

                    self.mock_urlopen.call_count,

                    2,
                )

                self.assertEqual(

                    self.get_sleep_delays(),

                    [2.0],
                )

    def test_server_error_retry_exhaustion(self):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=503,

                message="Service unavailable",
            )

            for _ in range(4)
        ]

        with self.assertRaises(
            GitHubServerError
        ) as context:

            self.client.rest(TEST_ENDPOINT)

        self.assertIn(

            "HTTP 503",

            str(context.exception),
        )

        self.assertEqual(

            self.mock_urlopen.call_count,

            4,
        )

        self.assertEqual(

            self.get_sleep_delays(),

            [2.0, 4.0, 8.0],
        )

    def test_server_error_respects_retry_after(self):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=503,

                message="Service unavailable",

                headers={

                    "Retry-After": "20",
                },
            ),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.get_sleep_delays(),

            [20.0],
        )


# =========================================================
# 14. Network Error Tests
# =========================================================

class NetworkErrorTests(
    GitHubClientTestCase
):

    def test_network_failure_is_retried(self):

        self.mock_urlopen.side_effect = [

            URLError("Connection failed"),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.mock_urlopen.call_count,

            2,
        )

        self.assertEqual(

            self.get_sleep_delays(),

            [2.0],
        )

    def test_timeout_is_retried(self):

        self.mock_urlopen.side_effect = [

            TimeoutError("Request timed out"),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.mock_urlopen.call_count,

            2,
        )

        self.assertEqual(

            self.get_sleep_delays(),

            [2.0],
        )

    def test_network_retry_exhaustion(self):

        self.mock_urlopen.side_effect = [

            URLError("Connection failed")

            for _ in range(4)
        ]

        with self.assertRaises(
            GitHubConnectionError
        ):

            self.client.rest(TEST_ENDPOINT)

        self.assertEqual(

            self.mock_urlopen.call_count,

            4,
        )

        self.assertEqual(

            self.get_sleep_delays(),

            [2.0, 4.0, 8.0],
        )


# =========================================================
# 15. Response Validation Tests
# =========================================================

class ResponseValidationTests(
    GitHubClientTestCase
):

    def test_invalid_json_response(self):

        self.mock_urlopen.return_value = (

            create_raw_response(

                b"Invalid JSON response"
            )
        )

        with self.assertRaises(
            GitHubResponseError
        ) as context:

            self.client.rest(TEST_ENDPOINT)

        self.assertIn(

            TEST_ENDPOINT,

            str(context.exception),
        )

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()

    def test_invalid_utf8_response(self):

        self.mock_urlopen.return_value = (

            create_raw_response(

                b"\xff\xfe\xfa"
            )
        )

        with self.assertRaises(
            GitHubResponseError
        ):

            self.client.rest(TEST_ENDPOINT)

        self.mock_sleep.assert_not_called()

    def test_http_404_is_not_retried(self):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=404,

                message="Not Found",
            )
        )

        with self.assertRaises(
            GitHubAPIError
        ) as context:

            self.client.rest(TEST_ENDPOINT)

        self.assertIn(

            "HTTP 404",

            str(context.exception),
        )

        self.mock_urlopen.assert_called_once()

        self.mock_sleep.assert_not_called()


# =========================================================
# 16. Request Throttling Tests
# =========================================================

class RequestThrottlingTests(
    GitHubClientTestCase
):

    def test_request_interval_is_enforced(self):

        client = GitHubClient(

            replace(

                self.settings,

                request_interval=0.5,
            )
        )

        self.mock_urlopen.side_effect = [

            create_json_response({}),

            create_json_response({}),
        ]

        with patch(

            f"{CLIENT_MODULE}.time.monotonic",

            side_effect=[

                100.0,

                100.1,

                100.5,
            ],
        ):

            client.rest(TEST_ENDPOINT)

            client.rest(TEST_ENDPOINT)

        self.mock_sleep.assert_called_once()

        self.assertAlmostEqual(

            self.get_sleep_delays()[0],

            0.4,

            places=6,
        )

    def test_no_wait_when_interval_already_elapsed(
        self,
    ):

        client = GitHubClient(

            replace(

                self.settings,

                request_interval=0.5,
            )
        )

        self.mock_urlopen.side_effect = [

            create_json_response({}),

            create_json_response({}),
        ]

        with patch(

            f"{CLIENT_MODULE}.time.monotonic",

            side_effect=[

                100.0,

                101.0,

                101.0,
            ],
        ):

            client.rest(TEST_ENDPOINT)

            client.rest(TEST_ENDPOINT)

        self.mock_sleep.assert_not_called()

    def test_disabled_throttling(self):

        self.mock_urlopen.side_effect = [

            create_json_response({}),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        self.client.rest(TEST_ENDPOINT)

        self.mock_sleep.assert_not_called()


# =========================================================
# 17. Retry Jitter Tests
# =========================================================

class RetryJitterTests(
    GitHubClientTestCase
):

    def test_positive_retry_jitter(self):

        client = GitHubClient(

            replace(

                self.settings,

                retry_jitter=1.0,
            )
        )

        with patch(

            f"{CLIENT_MODULE}.random.uniform",

            return_value=0.75,
        ):

            delay = client._retry_delay(

                attempt=0
            )

        self.assertEqual(

            delay,

            2.75,
        )

    def test_jitter_does_not_exceed_maximum_delay(
        self,
    ):

        client = GitHubClient(

            replace(

                self.settings,

                retry_jitter=1.0,
            )
        )

        with patch(

            f"{CLIENT_MODULE}.random.uniform",

            side_effect=lambda lower, upper: upper,
        ):

            delay = client._retry_delay(

                attempt=0,

                headers={

                    "Retry-After": "119.75",
                },

                rate_limit="secondary",
            )

        self.assertEqual(

            delay,

            120.0,
        )

    def test_no_jitter_when_maximum_delay_is_reached(
        self,
    ):

        client = GitHubClient(

            replace(

                self.settings,

                retry_jitter=1.0,
            )
        )

        with patch(

            f"{CLIENT_MODULE}.random.uniform"
        ) as mock_random:

            delay = client._retry_delay(

                attempt=1,

                rate_limit="secondary",
            )

        self.assertEqual(

            delay,

            120.0,
        )

        mock_random.assert_not_called()


# =========================================================
# 18. GraphQL Tests
# =========================================================

class GraphQLTests(
    GitHubClientTestCase
):

    def test_successful_graphql_request(self):

        payload = {

            "data": {

                "viewer": {

                    "login": TEST_USERNAME,
                },
            },
        }

        self.mock_urlopen.return_value = (

            create_json_response(payload)
        )

        result = self.client.graphql(

            "query { viewer { login } }"
        )

        self.assertEqual(

            result["viewer"]["login"],

            TEST_USERNAME,
        )

        request = (

            self.mock_urlopen.call_args.args[0]
        )

        self.assertEqual(

            request.get_method(),

            "POST",
        )

        self.assertEqual(

            request.full_url,

            self.settings.graphql_url,
        )

    def test_graphql_variables_are_serialized(self):

        self.mock_urlopen.return_value = (

            create_json_response({

                "data": {},
            })
        )

        self.client.graphql(

            "query Test($username: String!) "
            "{ user(login: $username) { login } }",

            {

                "username": TEST_USERNAME,
            },
        )

        request = (

            self.mock_urlopen.call_args.args[0]
        )

        body = json.loads(

            request.data.decode("utf-8")
        )

        self.assertEqual(

            body["variables"]["username"],

            TEST_USERNAME,
        )

    def test_graphql_error_diagnostics(self):

        self.mock_urlopen.return_value = (

            create_json_response({

                "errors": [

                    {

                        "type": "FORBIDDEN",

                        "message": (
                            "Resource not accessible "
                            "by integration"
                        ),

                        "path": [

                            "user",

                            "contributionsCollection",
                        ],
                    },
                ],
            })
        )

        with self.assertRaises(
            GitHubResponseError
        ) as context:

            self.client.graphql(

                "query { viewer { login } }"
            )

        error = str(context.exception)

        self.assertIn(

            "FORBIDDEN",

            error,
        )

        self.assertIn(

            "Resource not accessible",

            error,
        )

        self.assertIn(

            "user.contributionsCollection",

            error,
        )

        self.mock_sleep.assert_not_called()

    def test_graphql_partial_data_is_rejected(self):

        self.mock_urlopen.return_value = (

            create_json_response({

                "data": {

                    "user": None,
                },

                "errors": [

                    {

                        "message": "Partial query failure",
                    },
                ],
            })
        )

        with self.assertRaises(
            GitHubResponseError
        ):

            self.client.graphql(

                "query { viewer { login } }"
            )

    def test_graphql_missing_data(self):

        self.mock_urlopen.return_value = (

            create_json_response({})
        )

        with self.assertRaises(
            GitHubResponseError
        ):

            self.client.graphql(

                "query { viewer { login } }"
            )

    def test_contribution_collection_retrieval(self):

        collection = {

            "totalCommitContributions": 100,

            "totalPullRequestContributions": 10,

            "contributionCalendar": {

                "totalContributions": 120,

                "weeks": [],
            },
        }

        self.mock_urlopen.return_value = (

            create_json_response({

                "data": {

                    "user": {

                        "login": TEST_USERNAME,

                        "contributionsCollection": (
                            collection
                        ),
                    },
                },
            })
        )

        result = self.client.get_contributions()

        self.assertEqual(

            result,

            collection,
        )


# =========================================================
# 19. Sensitive Data Protection Tests
# =========================================================

class SensitiveDataProtectionTests(
    GitHubClientTestCase
):

    def test_configured_token_is_redacted(self):

        result = self.client._sanitize(

            f"Authorization: Bearer {TEST_TOKEN}"
        )

        self.assertNotIn(

            TEST_TOKEN,

            result,
        )

        self.assertIn(

            "[REDACTED]",

            result,
        )

    def test_token_is_not_exposed_in_http_errors(
        self,
    ):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=401,

                message=(

                    f"Invalid token: {TEST_TOKEN}"
                ),
            )
        )

        with self.assertRaises(
            GitHubAuthenticationError
        ) as context:

            self.client.rest(TEST_ENDPOINT)

        self.assertNotIn(

            TEST_TOKEN,

            str(context.exception),
        )

        self.assertNotIn(

            TEST_TOKEN,

            self.get_logs(),
        )

    def test_token_is_not_exposed_in_retry_logs(
        self,
    ):

        self.mock_urlopen.side_effect = [

            create_http_error(

                status=503,

                message=(

                    f"Temporary failure: {TEST_TOKEN}"
                ),
            ),

            create_json_response({}),
        ]

        self.client.rest(TEST_ENDPOINT)

        logs = self.get_logs()

        self.assertNotIn(

            TEST_TOKEN,

            logs,
        )

        self.assertIn(

            "[REDACTED]",

            logs,
        )

    def test_token_is_not_exposed_in_graphql_errors(
        self,
    ):

        self.mock_urlopen.return_value = (

            create_json_response({

                "errors": [

                    {

                        "message": (

                            f"Invalid token: {TEST_TOKEN}"
                        ),
                    },
                ],
            })
        )

        with self.assertRaises(
            GitHubResponseError
        ) as context:

            self.client.graphql(

                "query { viewer { login } }"
            )

        self.assertNotIn(

            TEST_TOKEN,

            str(context.exception),
        )

    def test_query_parameters_are_not_logged(self):

        endpoint = self.client._safe_endpoint(

            "https://api.github.com/users/MinaNasser"
            f"?token={TEST_TOKEN}&page=1"
        )

        self.assertEqual(

            endpoint,

            TEST_ENDPOINT,
        )

        self.assertNotIn(

            TEST_TOKEN,

            endpoint,
        )

    def test_multiline_log_injection_is_removed(self):

        result = self.client._sanitize(

            "Original message\n[FAKE SUCCESS]\r\n"
            "Injected message"
        )

        self.assertNotIn(
            "\n",
            result,
        )

        self.assertNotIn(
            "\r",
            result,
        )

    def test_settings_representation_hides_token(
        self,
    ):

        self.assertNotIn(

            TEST_TOKEN,

            repr(self.settings),
        )


# =========================================================
# 20. Repository Language Tests
# =========================================================

class RepositoryLanguageTests(
    GitHubClientTestCase
):

    def test_repository_language_statistics(self):

        self.mock_urlopen.return_value = (

            create_json_response({

                "C#": 100_000,

                "TypeScript": 50_000,

                "JavaScript": 10_000,
            })
        )

        result = self.client.get_repository_languages(

            TEST_REPOSITORY
        )

        self.assertEqual(

            result,

            {

                "C#": 100_000,

                "TypeScript": 50_000,

                "JavaScript": 10_000,
            },
        )

    def test_invalid_language_sizes_are_filtered(
        self,
    ):

        self.mock_urlopen.return_value = (

            create_json_response({

                "C#": 100_000,

                "TypeScript": 0,

                "JavaScript": -10,

                "Python": "100",

                "HTML": True,
            })
        )

        result = self.client.get_repository_languages(

            TEST_REPOSITORY
        )

        self.assertEqual(

            result,

            {

                "C#": 100_000,
            },
        )

    def test_invalid_repository_language_response(
        self,
    ):

        self.mock_urlopen.return_value = (

            create_json_response([])
        )

        with self.assertRaises(
            GitHubResponseError
        ):

            self.client.get_repository_languages(

                TEST_REPOSITORY
            )

    def test_repository_language_failure_is_propagated(
        self,
    ):

        self.mock_urlopen.side_effect = (

            create_http_error(

                status=403,

                message="Forbidden",

                url=TEST_REPOSITORY_URL,
            )
        )

        with self.assertRaises(
            GitHubPermissionError
        ):

            self.client.get_repository_languages(

                TEST_REPOSITORY
            )

        self.mock_urlopen.assert_called_once()

    def test_empty_repository_languages(self):

        self.mock_urlopen.return_value = (

            create_json_response({})
        )

        result = self.client.get_repository_languages(

            TEST_REPOSITORY
        )

        self.assertEqual(

            result,

            {},
        )


# =========================================================
# 21. Repository Filtering Tests
# =========================================================

class RepositoryFilteringTests(
    GitHubClientTestCase
):

    @staticmethod
    def create_repository(
        name: str,
        owner: str = TEST_USERNAME,
        private: bool = False,
        fork: bool = False,
        archived: bool = False,
    ) -> dict:

        return {

            "name": name,

            "full_name": f"{owner}/{name}",

            "owner": {

                "login": owner,
            },

            "private": private,

            "fork": fork,

            "archived": archived,

            "stargazers_count": 5,

            "forks_count": 2,
        }

    def test_only_eligible_owned_repositories_are_used(
        self,
    ):

        repository = self.create_repository(
            "public-repository"
        )

        self.mock_urlopen.return_value = (

            create_json_response([

                repository,

                repository,

                self.create_repository(

                    "private-repository",

                    private=True,
                ),

                self.create_repository(

                    "forked-repository",

                    fork=True,
                ),

                self.create_repository(

                    "external-repository",

                    owner="another-user",
                ),

                self.create_repository(

                    "archived-repository",

                    archived=True,
                ),
            ])
        )

        result = self.client.get_repositories(

            include_languages=False
        )

        self.assertEqual(

            {repository.name for repository in result},

            {

                "public-repository",

                "archived-repository",
            },
        )

        self.mock_urlopen.assert_called_once()

    def test_archived_repositories_can_be_excluded(
        self,
    ):

        client = GitHubClient(

            replace(

                self.settings,

                exclude_archived_repositories=True,
            )
        )

        self.mock_urlopen.return_value = (

            create_json_response([

                self.create_repository("active"),

                self.create_repository(

                    "archived",

                    archived=True,
                ),
            ])
        )

        result = client.get_repositories(

            include_languages=False
        )

        self.assertEqual(

            [repository.name for repository in result],

            ["active"],
        )

    def test_repository_collection_does_not_skip_failure(
        self,
    ):

        self.mock_urlopen.side_effect = [

            create_json_response([

                self.create_repository("first"),

                self.create_repository("second"),

                self.create_repository("third"),
            ]),

            create_json_response({

                "C#": 1000,
            }),

            create_http_error(

                status=403,

                message="Forbidden",
            ),
        ]

        with self.assertRaises(
            GitHubPermissionError
        ) as context:

            self.client.get_repositories(

                include_languages=True
            )

        self.assertIn(

            "/repos/MinaNasser/second/languages",

            str(context.exception),
        )

        self.assertEqual(

            self.mock_urlopen.call_count,

            3,
        )


# =========================================================
# 22. Generator Failure Protection Tests
# =========================================================

class GeneratorFailureProtectionTests(
    GitHubClientTestCase
):

    def test_repository_enrichment_aborts_on_failure(
        self,
    ):

        generator = StatisticsGenerator(
            self.settings
        )

        repositories = tuple(

            RepositoryStatistics(

                name=name,

                full_name=f"{TEST_USERNAME}/{name}",

                stars=0,

                forks=0,

                is_private=False,

                is_fork=False,

                is_archived=False,

                languages={},
            )

            for name in (

                "first",

                "second",

                "third",
            )
        )

        self.mock_urlopen.side_effect = [

            create_json_response({

                "C#": 1000,
            }),

            create_http_error(

                status=403,

                message="Forbidden",
            ),
        ]

        with self.assertRaises(
            GitHubPermissionError
        ):

            generator.enrich_repositories(

                repositories
            )

        self.assertEqual(

            self.mock_urlopen.call_count,

            2,
        )

        logs = self.get_logs()

        self.assertIn(

            "MinaNasser/second",

            logs,
        )

        self.assertIn(

            "Incomplete repository statistics",

            logs,
        )

        self.assertNotIn(

            "[3/3] Fetching languages",

            logs,
        )

    def test_generation_failure_prevents_asset_publishing(
        self,
    ):

        generator = StatisticsGenerator(
            self.settings
        )

        with (

            patch.object(

                generator,

                "fetch_snapshot",

                side_effect=GitHubPermissionError(

                    "Repository access forbidden."
                ),
            ),

            patch.object(

                generator,

                "generate_from_snapshot",
            ) as mock_generate,

            patch.object(

                generator,

                "publish_assets",
            ) as mock_publish,
        ):

            with self.assertRaises(
                GitHubPermissionError
            ):

                generator.generate()

        mock_generate.assert_not_called()

        mock_publish.assert_not_called()

        self.assertIn(

            "No SVG assets were replaced.",

            self.get_logs(),
        )


# =========================================================
# 23. Repository Exclusion Policy Tests
# =========================================================

BLOCKED_REPOSITORY = "MinaNasser/Netflix-colon"


class RepositoryExclusionPolicyTests(GitHubClientTestCase):

    def test_default_exclusion_is_case_insensitive(self):
        for name in (BLOCKED_REPOSITORY, BLOCKED_REPOSITORY.lower(), BLOCKED_REPOSITORY.upper()):
            with self.subTest(name=name):
                self.assertEqual(self.settings.get_repository_exclusion_reason(name), "trademark")
        self.assertFalse(self.settings.is_repository_excluded(TEST_REPOSITORY))
        self.assertFalse(self.settings.is_repository_excluded(BLOCKED_REPOSITORY + "-copy"))

    def test_exclusion_mapping_is_defensively_copied(self):
        source = {BLOCKED_REPOSITORY: "trademark"}
        settings = replace(self.settings, excluded_repositories=source)
        source.clear()
        self.assertTrue(settings.is_repository_excluded(BLOCKED_REPOSITORY))
        with self.assertRaises(TypeError):
            settings.excluded_repositories[TEST_REPOSITORY] = "test"

    def test_invalid_exclusion_configuration_is_rejected(self):
        for exclusions in (
            {"invalid": "reason"},
            {BLOCKED_REPOSITORY: " "},
            {BLOCKED_REPOSITORY: "reason\nnext"},
            {BLOCKED_REPOSITORY: "one", BLOCKED_REPOSITORY.lower(): "two"},
        ):
            with self.subTest(exclusions=exclusions), self.assertRaises(ValueError):
                replace(self.settings, excluded_repositories=exclusions)

    def test_empty_exclusion_policy_is_supported(self):
        settings = replace(self.settings, excluded_repositories={})
        self.assertEqual(settings.excluded_repository_count, 0)
        self.assertFalse(settings.is_repository_excluded(BLOCKED_REPOSITORY))

    def test_direct_excluded_language_request_never_reaches_api(self):
        with self.assertRaises(GitHubRepositoryExcludedError) as context:
            self.client.get_repository_languages(BLOCKED_REPOSITORY.upper())
        self.assertIn("trademark", str(context.exception))
        self.mock_urlopen.assert_not_called()
        self.mock_sleep.assert_not_called()

    def test_metadata_retains_excluded_repository_for_coverage(self):
        self.mock_urlopen.return_value = create_json_response([
            RepositoryFilteringTests.create_repository("Netflix-colon"),
            RepositoryFilteringTests.create_repository("allowed"),
        ])
        repositories = self.client.get_repositories(include_languages=False)
        self.assertEqual({repo.name for repo in repositories}, {"Netflix-colon", "allowed"})
        self.mock_urlopen.assert_called_once()

    def test_language_collection_only_requests_included_repository(self):
        self.mock_urlopen.side_effect = [
            create_json_response([
                RepositoryFilteringTests.create_repository("Netflix-colon"),
                RepositoryFilteringTests.create_repository("allowed"),
            ]),
            create_json_response({"C#": 100}),
        ]
        repositories = self.client.get_repositories(include_languages=True)
        self.assertEqual([repo.name for repo in repositories], ["allowed"])
        self.assertEqual(repositories[0].languages, {"C#": 100})
        self.assertEqual(self.mock_urlopen.call_count, 2)
        self.assertTrue(self.mock_urlopen.call_args.args[0].full_url.endswith("/repos/MinaNasser/allowed/languages"))
        self.assertIn("trademark", self.get_logs())


# =========================================================
# 24. Structured Repository Block Tests
# =========================================================

class RepositoryBlockTests(GitHubClientTestCase):

    def test_unconfigured_block_is_not_retried_or_silently_skipped(self):
        self.mock_urlopen.side_effect = create_http_error(
            403, "Repository access blocked",
            headers={"X-RateLimit-Remaining": "4889", "Retry-After": "60"},
            url=TEST_REPOSITORY_URL,
            block={"reason": "trademark", "created_at": "2025-06-26T13:29:15Z"},
        )
        with self.assertRaises(GitHubRepositoryBlockedError) as context:
            self.client.get_repository_languages(TEST_REPOSITORY)
        self.assertIsInstance(context.exception, GitHubPermissionError)
        self.assertEqual(context.exception.reason, "trademark")
        self.assertEqual(context.exception.endpoint, TEST_REPOSITORY_ENDPOINT)
        self.assertIn("block_reason=trademark", str(context.exception))
        self.mock_urlopen.assert_called_once()
        self.mock_sleep.assert_not_called()

    def test_generic_permission_error_remains_distinct(self):
        self.mock_urlopen.side_effect = create_http_error(403, "Forbidden", url=TEST_REPOSITORY_URL)
        with self.assertRaises(GitHubPermissionError) as context:
            self.client.get_repository_languages(TEST_REPOSITORY)
        self.assertNotIsInstance(context.exception, GitHubRepositoryBlockedError)
        self.mock_urlopen.assert_called_once()
        self.mock_sleep.assert_not_called()

    def test_block_reason_does_not_expose_token(self):
        self.mock_urlopen.side_effect = create_http_error(
            403, "Repository access blocked", url=TEST_REPOSITORY_URL,
            block={"reason": TEST_TOKEN},
        )
        with self.assertRaises(GitHubRepositoryBlockedError) as context:
            self.client.get_repository_languages(TEST_REPOSITORY)
        self.assertNotIn(TEST_TOKEN, str(context.exception))
        self.assertNotIn(TEST_TOKEN, context.exception.reason)
        self.assertNotIn(TEST_TOKEN, self.get_logs())


# =========================================================
# 25. Coverage and Generator Integration Tests
# =========================================================

class RepositoryCoverageTests(GitHubClientTestCase):

    @staticmethod
    def repositories():
        return (
            RepositoryStatistics(name="Netflix-colon", full_name=BLOCKED_REPOSITORY,
                                 stars=99, forks=88, languages={"JavaScript": 900}),
            RepositoryStatistics(name="allowed", full_name="MinaNasser/allowed",
                                 stars=5, forks=2, languages={"C#": 100}),
            RepositoryStatistics(name="private", full_name="MinaNasser/private", is_private=True),
        )

    def test_coverage_counts_only_matched_eligible_exclusions(self):
        settings = replace(self.settings, excluded_repositories={
            BLOCKED_REPOSITORY: "trademark", "MinaNasser/missing": "test",
            "MinaNasser/private": "test",
        })
        generator = StatisticsGenerator(settings)
        included, coverage = generator.prepare_repositories(self.repositories())
        self.assertEqual([repo.name for repo in included], ["allowed"])
        self.assertEqual(coverage.eligible_repositories, 2)
        self.assertEqual(coverage.included_repositories, 1)
        self.assertEqual(coverage.excluded_repository_count, 1)
        self.assertEqual(coverage.excluded_repositories[0].full_name, BLOCKED_REPOSITORY)
        self.assertEqual(coverage.excluded_repositories[0].reason, "trademark")
        self.mock_urlopen.assert_not_called()

    def test_aggregation_excludes_stars_forks_and_language_bytes(self):
        analytics = StatisticsAnalytics(self.settings)
        stats = analytics.calculate_statistics(self.repositories(), contributions={"totalCommitContributions": 42})
        languages = analytics.calculate_languages(self.repositories())
        self.assertEqual((stats.total_repositories, stats.total_stars, stats.total_forks), (1, 5, 2))
        self.assertEqual(stats.total_commits, 42)
        self.assertEqual([(item.name, item.bytes_count, item.percentage) for item in languages], [("C#", 100, 100.0)])

    def test_snapshot_preserves_matched_coverage(self):
        analytics = StatisticsAnalytics(self.settings)
        included, coverage = analytics.apply_repository_exclusions(self.repositories())
        user = GitHubUser(TEST_USERNAME, "Test User", "", "")
        snapshot = analytics.create_snapshot(user, included, repository_coverage=coverage)
        self.assertEqual(snapshot.repository_coverage, coverage)
        self.assertEqual(snapshot.statistics.total_repositories, 1)

    def test_enrichment_rejects_excluded_input_before_any_request(self):
        generator = StatisticsGenerator(self.settings)
        with self.assertRaises(GitHubResponseError):
            generator.enrich_repositories(tuple(reversed(self.repositories()[:2])))
        self.mock_urlopen.assert_not_called()

    def test_preparation_then_enrichment_requests_only_allowed_repository(self):
        generator = StatisticsGenerator(self.settings)
        included, coverage = generator.prepare_repositories(self.repositories())
        self.mock_urlopen.return_value = create_json_response({"C#": 100})
        enriched = generator.enrich_repositories(included)
        self.assertEqual(len(enriched), coverage.included_repositories)
        self.assertEqual(enriched[0].languages, {"C#": 100})
        self.mock_urlopen.assert_called_once()
        self.assertTrue(self.mock_urlopen.call_args.args[0].full_url.endswith("/repos/MinaNasser/allowed/languages"))

    def test_empty_inventory_has_zero_matched_exclusions(self):
        included, coverage = StatisticsGenerator(self.settings).prepare_repositories(())
        self.assertEqual(included, ())
        self.assertEqual(coverage.eligible_repositories, 0)
        self.assertEqual(coverage.included_repositories, 0)
        self.assertEqual(coverage.excluded_repository_count, 0)
        self.mock_urlopen.assert_not_called()

    def test_unexpected_repository_block_prevents_publishing(self):
        generator = StatisticsGenerator(self.settings)
        with patch.object(generator, "fetch_snapshot", side_effect=GitHubRepositoryBlockedError(
            "Repository access blocked", reason="trademark", endpoint=TEST_REPOSITORY_ENDPOINT,
        )), patch.object(generator, "publish_assets") as publish:
            with self.assertRaises(GitHubRepositoryBlockedError):
                generator.generate()
        publish.assert_not_called()


# =========================================================
# 26. Historical Contribution Tests
# =========================================================

class HistoricalContributionTests(GitHubClientTestCase):
    @staticmethod
    def collection(window, count=2):
        days = []
        for index in range(window.total_days):
            day = window.start_date + timedelta(days=index)
            days.append({"date": day.isoformat(), "weekday": (day.weekday()+1)%7,
                         "contributionCount": count, "contributionLevel": "FIRST_QUARTILE" if count else "NONE"})
        return {"totalCommitContributions": window.total_days * count,
                "totalPullRequestContributions": 1, "totalIssueContributions": 2,
                "totalPullRequestReviewContributions": 3,
                "totalRepositoriesWithContributedCommits": 4,
                "contributionCalendar": {"totalContributions": window.total_days * count,
                                         "weeks": [{"contributionDays": days}]}}

    def user(self):
        return GitHubUser(TEST_USERNAME, "Test User", "", "", created_at="2020-01-01T10:00:00Z")

    def test_windows_cover_leap_year_without_overlap(self):
        start, end = date(2020,1,1), date(2021,1,1)
        windows = self.client.build_contribution_windows(start, end)
        self.assertEqual([w.total_days for w in windows], [365, 2])
        self.assertEqual(windows[0].start_date, start)
        self.assertEqual(windows[-1].end_date, end)
        self.assertEqual(windows[0].end_date + timedelta(days=1), windows[1].start_date)

    def test_single_day_window(self):
        day = date(2020,2,29)
        self.assertEqual(self.client.build_contribution_windows(day, day), (ContributionQueryWindow(day, day),))

    def test_reversed_period_rejected(self):
        with self.assertRaises(ValueError):
            self.client.build_contribution_windows(date(2020,2,1), date(2020,1,1))

    def test_history_aggregates_all_windows(self):
        with patch.object(self.client, "get_contribution_window", side_effect=lambda window, **kwargs: self.collection(window)) as fetch:
            history = self.client.get_contribution_history(self.user(), end_date=date(2021,1,1))
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(history.start_date, date(2020,1,1))
        self.assertEqual(history.end_date, date(2021,1,1))
        self.assertEqual(history.total_days, 367)
        self.assertEqual(history.total_contributions, 734)
        self.assertEqual(history.total_commits, 734)
        self.assertEqual((history.total_pull_requests, history.total_issues, history.total_reviews), (2,4,6))
        self.assertIsNone(history.contributed_repositories)
        self.assertTrue(history.coverage.is_complete)
        self.assertEqual(len({d.contribution_date for d in history.days}), 367)

    def test_missing_duplicate_and_invalid_days_rejected(self):
        window = ContributionQueryWindow(date(2020,2,28), date(2020,3,1))
        for defect in ("missing", "duplicate", "negative", "boolean", "weekday", "level", "total"):
            with self.subTest(defect=defect):
                payload = self.collection(window)
                calendar = payload["contributionCalendar"]
                days = calendar["weeks"][0]["contributionDays"]
                if defect == "missing": days.pop()
                elif defect == "duplicate": days.append(days[0].copy())
                elif defect == "negative": days[0]["contributionCount"] = -1
                elif defect == "boolean": days[0]["contributionCount"] = True
                elif defect == "weekday": days[0]["weekday"] = 9
                elif defect == "level": days[0]["contributionLevel"] = "INVALID"
                elif defect == "total": calendar["totalContributions"] += 1
                with self.assertRaises(GitHubResponseError):
                    self.client._parse_contribution_window(window, payload)

    def test_window_failure_aborts_history(self):
        with patch.object(self.client, "get_contribution_window", side_effect=[self.collection(ContributionQueryWindow(date(2020,1,1), date(2020,12,30))), GitHubResponseError("Failed window")]) as fetch:
            with self.assertRaises(GitHubResponseError):
                self.client.get_contribution_history(self.user(), end_date=date(2021,1,1))
        self.assertEqual(fetch.call_count, 2)

    def test_history_requires_authentication(self):
        client = GitHubClient(replace(self.settings, token=""))
        with self.assertRaises(GitHubAuthenticationError):
            client.get_contribution_history(self.user())
        self.mock_urlopen.assert_not_called()

    def test_graphql_window_uses_utc_boundaries(self):
        window = ContributionQueryWindow(date(2020,2,29), date(2020,2,29))
        payload = self.collection(window)
        self.mock_urlopen.return_value = create_json_response({"data": {"user": {"login": TEST_USERNAME, "contributionsCollection": payload}}})
        self.assertEqual(self.client.get_contribution_window(window, as_of=datetime(2020,3,1,tzinfo=timezone.utc)), payload)
        variables = json.loads(self.mock_urlopen.call_args.args[0].data)["variables"]
        self.assertEqual(datetime.fromisoformat(variables["from"]), datetime(2020,2,29,tzinfo=timezone.utc))
        self.assertEqual(datetime.fromisoformat(variables["to"]), datetime(2020,2,29,23,59,59,tzinfo=timezone.utc))

    def test_incomplete_history_prevents_publishing(self):
        generator = StatisticsGenerator(self.settings)
        with patch.object(generator, "fetch_snapshot", side_effect=GitHubResponseError("Incomplete history")), patch.object(generator, "publish_assets") as publish:
            with self.assertRaises(GitHubResponseError):
                generator.generate()
        publish.assert_not_called()


# =========================================================
# 27. Test Execution
# =========================================================

if __name__ == "__main__":

    unittest.main(

        verbosity=2
    )