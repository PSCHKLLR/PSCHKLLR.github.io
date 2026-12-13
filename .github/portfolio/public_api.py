"""Bounded, anonymous reads from the two approved public APIs."""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

GITHUB = "https://api.github.com/repos/"
PUB = "https://pub.dev/api/packages/"
MAX_RESPONSE = 4 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class PublicAPI:
    def __init__(self, opener=None, sleep=time.sleep):
        self.opener = opener or build_opener(NoRedirect())
        self.sleep = sleep
        self.remaining = 50

    def get(self, url, *, optional=False):
        if not url.startswith((GITHUB, PUB)):
            raise ValueError("unregistered API")
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "portfolio-sync"})
        for attempt in range(3):
            if self.remaining <= 0:
                raise ValueError("request budget exhausted")
            self.remaining -= 1
            delay = 2**attempt
            try:
                with self.opener.open(request, timeout=10) as response:
                    if 'rel="next"' in response.headers.get("Link", ""):
                        raise ValueError("incomplete paginated response")
                    body = response.read(MAX_RESPONSE + 1)
                if len(body) > MAX_RESPONSE:
                    raise ValueError("response exceeds size limit")
                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError("invalid API object")
                return data
            except HTTPError as error:
                with error:
                    if optional and error.code == 404:
                        return None
                    if error.code not in (408, 429) and not 500 <= error.code <= 599:
                        raise ValueError(f"HTTP {error.code}") from None
                    retry = error.headers.get("Retry-After")
                    if retry is not None:
                        if not retry.isdecimal() or len(retry) > 2 or int(retry) > 10:
                            raise ValueError("retry exceeds time budget") from None
                        delay = int(retry)
            except (URLError, OSError):
                pass
            if attempt < 2:
                self.sleep(delay)
        raise ValueError("public API retries exhausted")
