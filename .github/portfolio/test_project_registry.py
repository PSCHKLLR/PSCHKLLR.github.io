import json
from pathlib import Path
import unittest

from project_registry import load_registry, validate_registry


class ProjectRegistryTests(unittest.TestCase):
    def test_shared_fixtures(self):
        cases = json.loads((Path(__file__).parent / "fixtures/registry.json").read_text())
        base = cases["base"]
        for name, patch in cases["valid"].items():
            with self.subTest(name=name):
                validate_registry([base | patch])
        for name, patch in cases["invalid"].items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_registry([base | patch])
        with self.assertRaises(ValueError):
            validate_registry([base, base])
        del base["repository"]
        with self.assertRaises(ValueError):
            validate_registry([base])
        validate_registry([base | {"syncStrategy": "manual", "syncEnabled": False, "include": []}])

    def test_pilot_destinations_match_the_local_collection(self):
        pilot = load_registry()[0]
        self.assertEqual("flutter_true_time", pilot["slug"])
        root = Path(__file__).resolve().parents[2] / "_astro/src/content/docs/docs" / pilot["slug"]
        topics = {pilot["routeMap"].get(name, Path(name).stem) for name in pilot["include"]
                  if name.endswith(".md")}
        self.assertEqual({page.stem for page in root.glob("*.md")}, topics)
        self.assertTrue((root / "index.mdx").exists())
        self.assertTrue((root / "statistics.mdx").exists())
