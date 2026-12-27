# SPDX-License-Identifier: Apache-2.0
"""Offline source labeling only. Test with empty responses and no network."""
import unittest
from pathlib import Path
from unittest.mock import patch

import killinchu_live_feeds as feeds


class AirSourceTests(unittest.TestCase):
    def setUp(self):
        cache = patch.object(feeds, "_CACHE", {})
        cache.start()
        self.addCleanup(cache.stop)
        network = patch.object(feeds.urllib.request, "urlopen", side_effect=AssertionError("offline test"))
        self.net = network.start()
        self.addCleanup(network.stop)
        self.addCleanup(self.net.assert_not_called)

    def test_live_and_cached_labels_follow_successful_source(self):
        for index, expected in enumerate(("adsb.lol", "adsb.fi", "airplanes.live", "adsb.lol")):
            with self.subTest(provider=expected, position=index):
                feeds._CACHE.clear()
                events = [TimeoutError()] * index + [{"ac": []}]
                with patch.object(feeds, "_http_get", side_effect=events) as get:
                    first = feeds.get_feed("air")
                    selected = get.call_args.args[0]
                    second = feeds.get_feed("air")
                    self.assertEqual(get.call_count, index + 1)
                feeds._CACHE["air"]["ts"] = 0
                with patch.object(feeds, "_fetch", side_effect=TimeoutError()):
                    stale = feeds.get_feed("air")
                self.assertEqual(stale["mode"], "cached")
                for result in (first, second, stale):
                    self.assertEqual(result["source_url"], selected)
                    self.assertEqual(result["data"]["endpoint"], selected)
                    self.assertIn(expected, result["source"])
                    label = result["data"]["attribution"]
                    self.assertIn(expected, label)
                    self.assertEqual("ODbL" in label, expected == "adsb.lol")
                    if expected == "adsb.fi":
                        self.assertIn("https://adsb.fi/", label)
                        self.assertIn("non-commercial", label)
                    if expected == "airplanes.live":
                        self.assertIn("NOT_ESTABLISHED", label)

    def test_old_snapshot_attribution_is_recomputed_without_mutation(self):
        url = "https://opendata.adsb.fi/api/v2/mil"
        snapshot = {"endpoint": url, "attribution": "old label", "aircraft": []}
        with patch.object(feeds, "_fetch", side_effect=TimeoutError()), \
                patch.object(feeds, "_load_snapshot", return_value=snapshot):
            value = feeds.get_feed("air")
        self.assertEqual(value["source_url"], url)
        self.assertIn("adsb.fi", value["data"]["attribution"])
        self.assertEqual(snapshot["attribution"], "old label")

    def test_missing_or_unrecognized_source_never_inherits_primary_rights(self):
        for url in [None, "https://api.adsb.lol.example.org/", [], "https://api.adsb.lol/v2/unrecognized"]:
            with self.subTest(endpoint=url):
                data = {"aircraft": [], "endpoint": url, "attribution": "old label"}
                with patch.object(feeds, "_fetch", side_effect=TimeoutError()), \
                        patch.object(feeds, "_load_snapshot", return_value=data):
                    result = feeds.get_feed("air")
                self.assertFalse(result["source_url"])
                self.assertIn("NOT_ESTABLISHED", result["data"]["attribution"])
                self.assertNotIn("ODbL", result["data"]["attribution"])

    def test_missing_payload_and_unrelated_feed(self):
        with patch.object(feeds, "_fetch", side_effect=TimeoutError()), \
                patch.object(feeds, "_load_snapshot", return_value=None):
            result = feeds.get_feed("air")
        self.assertIsNone(result["data"])
        self.assertFalse(result["source_url"])
        other = {"vessels": []}
        with patch.object(feeds, "_fetch", return_value=other):
            result = feeds.get_feed("ais")
        self.assertEqual(result["source_url"], feeds._SOURCE["ais"][1])
        self.assertIs(result["data"], other)

    def test_mirror_lists_all_fallbacks(self):
        notice = Path(__file__).resolve().parents[1] / "datasets/killinchu-osint-corpus/LICENSE.md"
        body = notice.read_text(encoding="utf-8")
        for provider in ("adsb.lol", "adsb.fi", "airplanes.live", "Digitraffic"):
            self.assertIn(provider, body)
        self.assertIn("NOT_ESTABLISHED", body)
        self.assertIn("non-commercial", body)


class AirSourceMetadataTests(unittest.IsolatedAsyncioTestCase):
    async def test_index_and_status_use_cached_provider_without_fetching(self):
        import json
        from starlette.applications import Starlette

        app = Starlette()
        feeds.register(app)
        routes = {route.name: route.endpoint for route in app.router.routes}
        for endpoint, provider in (
            (feeds._SOURCE["air"][1], "adsb.lol"),
            (feeds._AIR_ALL, "adsb.lol"),
            (feeds._AIR_FI, "adsb.fi"),
            (feeds._AIR_LIVE, "airplanes.live"),
            ("https://example.org/", None),
            ([], None),
            (None, None),
        ):
            cache = {} if endpoint is None else {
                "air": {"data": {"endpoint": endpoint}, "mode": "live", "iso": "test"}
            }
            with self.subTest(endpoint=endpoint), patch.object(feeds, "_CACHE", cache), \
                    patch.object(feeds, "_fetch", side_effect=AssertionError("offline")) as fetch:
                index = json.loads((await routes["killinchu_live_index"](None)).body)["feeds"]
                status = json.loads((await routes["killinchu_feeds_status"](None)).body)["feeds"]
                air = next(row for row in index if row["feed"] == "air")
                self.assertIn(provider or "Unknown ADS-B provider", air["source"])
                self.assertEqual(air["source_url"], endpoint if provider else "")
                self.assertEqual(status["air"]["source"], air["source"])
                self.assertEqual(status["ais"]["source"], feeds._SOURCE["ais"][0])
                fetch.assert_not_called()
