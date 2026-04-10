#!/usr/bin/env python3
"""
xkcd API client generated from openapi.yaml specification.

Reads the OpenAPI spec to discover the server URL and endpoint path,
then fetches the latest comic and prints its title and image URL.
"""

import json
import urllib.request
import urllib.error
import sys
from pathlib import Path


def load_spec(spec_path: str = "openapi.yaml") -> dict:
    """Load and parse the OpenAPI specification."""
    try:
        import yaml
        with open(spec_path) as f:
            return yaml.safe_load(f)
    except ImportError:
        # Fallback: parse YAML manually for the simple structures we need
        return _parse_minimal_yaml(spec_path)


def _parse_minimal_yaml(spec_path: str) -> dict:
    """
    Minimal YAML parser for the subset of OpenAPI spec fields we need:
    - servers[0].url
    - paths keys (to find the /info.0.json endpoint)
    """
    spec = {"servers": [], "paths": {}}
    current_server = None
    current_path = None
    in_servers = False
    in_paths = False

    with open(spec_path) as f:
        for raw_line in f:
            line = raw_line.rstrip()
            stripped = line.lstrip()
            indent = len(line) - len(stripped)

            if stripped.startswith("servers:"):
                in_servers = True
                in_paths = False
                continue

            if stripped.startswith("paths:"):
                in_paths = True
                in_servers = False
                continue

            if stripped and not stripped.startswith("#") and indent == 0 and ":" in stripped:
                key = stripped.split(":")[0]
                if key not in ("servers", "paths"):
                    in_servers = False
                    in_paths = False

            if in_servers:
                if stripped.startswith("- url:"):
                    url = stripped.split("url:", 1)[1].strip()
                    current_server = {"url": url}
                    spec["servers"].append(current_server)
                elif stripped.startswith("url:") and current_server is not None:
                    current_server["url"] = stripped.split("url:", 1)[1].strip()

            if in_paths and indent == 2 and stripped.endswith(":"):
                path_key = stripped.rstrip(":")
                spec["paths"][path_key] = {}
                current_path = path_key

    return spec


def get_base_url(spec: dict) -> str:
    """Extract the base server URL from the spec."""
    servers = spec.get("servers", [])
    if not servers:
        raise ValueError("No servers defined in OpenAPI spec")
    return servers[0]["url"].rstrip("/")


def get_latest_comic_path(spec: dict) -> str:
    """Find the path for the getLatestComic operation."""
    paths = spec.get("paths", {})
    for path, methods in paths.items():
        if isinstance(methods, dict):
            for method, operation in methods.items():
                if isinstance(operation, dict):
                    if operation.get("operationId") == "getLatestComic":
                        return path
    # Fallback to the well-known xkcd path
    return "/info.0.json"


def fetch_comic(url: str) -> dict:
    """Fetch comic data from the given URL."""
    req = urllib.request.Request(url, headers={"User-Agent": "xkcd-openapi-client/1.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    spec_path = Path(__file__).parent / "openapi.yaml"

    print(f"Loading OpenAPI spec from: {spec_path}")
    spec = load_spec(str(spec_path))

    base_url = get_base_url(spec)
    endpoint_path = get_latest_comic_path(spec)
    url = base_url + endpoint_path

    print(f"Fetching latest comic from: {url}\n")

    try:
        comic = fetch_comic(url)
    except urllib.error.URLError as e:
        print(f"Error fetching comic: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Title:     {comic['title']}")
    print(f"Comic #:   {comic['num']}")
    print(f"Image URL: {comic['img']}")
    print(f"Alt text:  {comic['alt']}")
    print(f"Published: {comic['year']}-{comic['month'].zfill(2)}-{comic['day'].zfill(2)}")


if __name__ == "__main__":
    main()
