import argparse
import concurrent.futures
import http.client
import json
import re
import sys
from urllib.parse import urlsplit
from pathlib import Path

FEEDS = {
    "codex": ("https://registry.npmjs.org/@openai%2fcodex/latest", "version"),
    "claude-code": ("https://registry.npmjs.org/@anthropic-ai%2fclaude-code/latest", "version"),
    "opencode": ("https://registry.npmjs.org/@opencode%2fcli/latest", "version"),
    "opencode-legacy": ("https://registry.npmjs.org/opencode-ai/latest", "version"),
    "wrangler": ("https://registry.npmjs.org/wrangler/latest", "version"),
    "github-cli": ("https://api.github.com/repos/cli/cli/releases/latest", "tag_name"),
}
STABLE = re.compile(r"v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\Z")

def parse_version(raw):
    m = STABLE.fullmatch(raw) if isinstance(raw, str) else None
    if not m:
        raise ValueError("invalid or prerelease version")
    return tuple(map(int, m.groups()))

def report(old, observed):
    baseline = dict(old)
    updates, errors, regressions = {}, {}, {}
    for name, val in sorted(observed.items()):
        if isinstance(val, dict):
            errors[name] = val["error"]
            continue
        new = parse_version(val)
        if name in old and new < parse_version(old[name]):
            regressions[name] = {"previous": old[name], "observed": val}
            continue
        baseline[name] = val
        if name in old and new > parse_version(old[name]):
            updates[name] = {"from": old[name], "to": val}
    return {"baseline": baseline, "updates": updates, "errors": errors,
            "regressions": regressions, "needs_review": bool(updates or regressions or errors)}

def read_feed(name):
    try:
        url, field = FEEDS[name]
        target = urlsplit(url)
        if (
            target.scheme != "https"
            or target.netloc not in {"registry.npmjs.org", "api.github.com"}
            or target.query
            or target.fragment
        ):
            raise ValueError("unexpected endpoint")
        connection = http.client.HTTPSConnection(target.netloc, timeout=8)
        try:
            connection.request(
                "GET", target.path,
                headers={"User-Agent": "release-scan-example/1", "Accept": "application/json"},
            )
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError("unexpected HTTP response")
            raw = response.read(1_000_001)
        finally:
            connection.close()
        if len(raw) > 1_000_000:
            raise ValueError("response too large")
        data = json.loads(raw)
        version = parse_version(data[field])
        return name, ".".join(map(str, version))
    except (OSError, KeyError, ValueError, TypeError, http.client.HTTPException):
        return name, {"error": "source unavailable or invalid"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    old = json.loads(args.baseline.read_text(encoding="utf-8-sig")) if args.baseline else {}
    if not isinstance(old, dict) or any(name not in FEEDS for name in old):
        sys.exit("invalid baseline")
    for val in old.values():
        parse_version(val)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        observed = dict(pool.map(read_feed, FEEDS))
    print(json.dumps(report(old, observed), sort_keys=True))

if __name__ == "__main__":
    main()