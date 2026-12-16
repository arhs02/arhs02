import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from generate_card import (  # noqa: E402
    ASCII_ART,
    ProfileStats,
    parse_graphql_stats,
    render_svg,
)


class GenerateCardTests(unittest.TestCase):
    def test_render_dark_and_light_valid_xml(self) -> None:
        stats = ProfileStats(contributions=1014, merged_prs=107, repositories=81)

        dark_svg = render_svg(stats, "dark")
        light_svg = render_svg(stats, "light")

        dark_root = ET.fromstring(dark_svg)
        light_root = ET.fromstring(light_svg)

        self.assertEqual(dark_root.attrib.get("viewBox"), "0 0 840 224")
        self.assertEqual(light_root.attrib.get("viewBox"), "0 0 840 224")
        self.assertIn("#0d1117", dark_svg)
        self.assertIn("#ffffff", light_svg)

        self.assertEqual(len(ASCII_ART), 6)
        self.assertTrue(ASCII_ART[4].endswith("███████║"))
        self.assertTrue(ASCII_ART[5].endswith("╚══════╝"))

        for line in ASCII_ART:
            self.assertIn(line, dark_svg)
            self.assertIn(line, light_svg)

        expected_stats = "1,014 contribs (1y) · 107 PRs · 81 repos"
        self.assertIn(expected_stats, dark_svg)
        self.assertIn(expected_stats, light_svg)

    def test_render_is_deterministic(self) -> None:
        stats = ProfileStats(contributions=500, merged_prs=42, repositories=19)
        first = render_svg(stats, "dark")
        second = render_svg(stats, "dark")
        self.assertEqual(first, second)

    def test_render_escapes_xml_special_chars(self) -> None:
        stats = ProfileStats(contributions=10, merged_prs=2, repositories=3)
        svg = render_svg(stats, "light", role="A & B <dev>")
        root = ET.fromstring(svg)
        self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertIn("A &amp; B &lt;dev&gt;", svg)

    def test_render_handles_zero_and_large_numbers(self) -> None:
        zero_svg = render_svg(ProfileStats(0, 0, 0), "dark")
        large_svg = render_svg(ProfileStats(12345, 1234, 999), "light")

        ET.fromstring(zero_svg)
        ET.fromstring(large_svg)

        self.assertIn("0 contribs (1y) · 0 PRs · 0 repos", zero_svg)
        self.assertIn("12,345 contribs (1y) · 1,234 PRs · 999 repos", large_svg)

    def test_render_rejects_unknown_theme(self) -> None:
        stats = ProfileStats(contributions=1, merged_prs=1, repositories=1)
        with self.assertRaises(ValueError):
            render_svg(stats, "sepia")

    def test_parse_graphql_stats_valid_and_errors(self) -> None:
        payload = {
            "data": {
                "user": {
                    "repositories": {"totalCount": 81},
                    "pullRequests": {"totalCount": 107},
                    "contributionsCollection": {
                        "contributionCalendar": {"totalContributions": 1014}
                    },
                }
            }
        }
        parsed = parse_graphql_stats(payload)
        self.assertEqual(
            parsed,
            ProfileStats(contributions=1014, merged_prs=107, repositories=81),
        )

        with self.assertRaises(ValueError):
            parse_graphql_stats({"errors": [{"message": "Bad credentials"}]})

        with self.assertRaises(ValueError):
            parse_graphql_stats({"data": {"user": None}})


if __name__ == "__main__":
    unittest.main()
