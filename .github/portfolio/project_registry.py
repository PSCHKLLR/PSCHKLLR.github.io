"""Load the same reviewed project mappings as Astro without performing I/O beyond local files."""

import json
from pathlib import Path

from jsonschema import Draft7Validator

DATA = Path(__file__).resolve().parents[2] / "_astro/src/data"
SCHEMA = Draft7Validator(json.loads((DATA / "project-registry.schema.json").read_text()))


def validate_registry(records):
    error = next(SCHEMA.iter_errors(records), None)
    if error:
        raise ValueError(f"Invalid registry at {error.json_path}: {error.message}")

    slugs = set()
    for project in records:
        slug = project["slug"]
        if slug in slugs:
            raise ValueError(f"Duplicate project: {slug}")
        slugs.add(slug)
        routes = project.get("routeMap", {})
        assets = project.get("assetMap", {})
        sources = set(project["include"])
        if (routes.keys() | assets.keys()) - sources or sources.intersection(project["exclude"]):
            raise ValueError(f"{slug}: inconsistent file selection")

        destinations = set()
        for source in sources:
            if source.endswith(".md"):
                topic = Path(source).stem
                target = routes.get(source, topic if "/" in source else None)
            else:
                target = assets.get(source)
                if target and Path(target).suffix != Path(source).suffix:
                    raise ValueError(f"{slug}: changed asset type")
            if not target or target in ("index", "statistics") or target in destinations:
                raise ValueError(f"{slug}: missing, reserved or duplicate destination for {source}")
            destinations.add(target)
    return records


def load_registry(path=DATA / "project-registry.json"):
    return validate_registry(json.loads(path.read_text(encoding="utf-8")))
