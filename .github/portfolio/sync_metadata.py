"""Read public release facts separately from the verified documentation snapshot."""

from datetime import datetime
import re

STABLE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
SHA = re.compile("[0-9a-f]{40}")
PLATFORMS = {"android", "ios", "linux", "macos", "web", "windows"}


def version(value):
    if not isinstance(value, str) or not STABLE.fullmatch(value):
        raise ValueError("expected a stable major.minor.patch version")
    return tuple(map(int, value.split(".")))


def commit_id(value):
    if not isinstance(value, str) or not SHA.fullmatch(value):
        raise ValueError("invalid commit or object ID")
    return value


def release_info(data):
    if data is None:
        return None
    if data["draft"] is not False or data["prerelease"] is not False:
        raise ValueError("release is not stable")
    tag = data["tag_name"]
    number = tag.removeprefix("v")
    version(number)
    published = data["published_at"]
    if not datetime.fromisoformat(published).tzinfo:
        raise ValueError("missing publication timezone")
    return {"tag": tag, "version": number, "publishedAt": published}


def package_info(package, data):
    if not package:
        return None
    result = {"name": package, "available": False, "version": None, "platforms": None}
    if data is None:
        return result
    if data["name"] != package:
        raise ValueError("unexpected pub.dev package")
    latest = data["latest"]
    if latest.get("retracted", False) is not False:
        return result
    number = latest["version"]
    version(number)
    spec = latest["pubspec"]
    if spec["name"] != package or spec["version"] != number:
        raise ValueError("pubspec does not match package")
    declared = spec.get("platforms")
    if declared is None:
        declared = spec.get("flutter", {}).get("plugin", {}).get("platforms")
    if declared is not None:
        if not isinstance(declared, dict):
            raise ValueError("invalid platform declarations")
        result["platforms"] = sorted(PLATFORMS.intersection(declared)) or None
    return {**result, "available": True, "version": number}


def verify_package(release, package):
    if release is None:
        raise ValueError("no stable GitHub release")
    if package is not None:
        if not package["available"]:
            raise ValueError("package unavailable")
        if release["version"] != package["version"]:
            raise ValueError("package and release versions disagree")
    return release["version"]


def count(data, key):
    value = data.get(key)
    if value is not None and (type(value) is not int or not 0 <= value < 2**53):
        raise ValueError("invalid repository count")
    return value


def metadata(repo, release, package, license_data, manifest):
    """Only the manifest identifies the docs. Never infer it from the advertised release."""
    spdx = (license_data or {}).get("license") or {}
    license_id = spdx.get("spdx_id")
    if license_id in ("NOASSERTION", "OTHER"):
        license_id = None
    if license_id is not None and not re.fullmatch(r"[A-Za-z0-9.+-]{1,80}", license_id):
        raise ValueError("invalid license identifier")
    documented = None
    if manifest:
        number = manifest["version"]
        if number is not None:
            version(number)
        documented = {"version": number, "commit": commit_id(manifest["commit"])}
    return {
        "repository": repo["full_name"],
        "stars": count(repo, "stargazers_count"),
        "forks": count(repo, "forks_count"),
        "license": license_id,
        "release": release,
        "package": package,
        "documented": documented,
    }
