"""Regression tests for strict OSM agricultural mandi filtering."""
from __future__ import annotations
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import main


class OSMMarketFilterTests(unittest.TestCase):
    def test_accepts_named_agricultural_marketplace(self):
        self.assertTrue(main._is_agricultural_market({"amenity": "marketplace"}, "Azadpur Mandi"))
        self.assertTrue(main._is_agricultural_market({"amenity": "marketplace"}, "Sabzi Mandi"))
        self.assertTrue(main._is_agricultural_market({"amenity": "marketplace"}, "Krishi Upaj Mandi Samiti"))

    def test_accepts_explicit_wholesale_or_agricultural_market_tag(self):
        self.assertTrue(main._is_agricultural_market({"marketplace": "wholesale"}, "Central Produce Yard"))
        self.assertTrue(main._is_agricultural_market({"marketplace": "agricultural"}, "Farmers Market"))
        self.assertTrue(main._is_agricultural_market({"amenity": "marketplace", "marketplace:type": "agricultural"}, "Kisan Produce Yard"))

    def test_rejects_mandir_even_when_name_contains_similar_letters(self):
        self.assertFalse(main._is_agricultural_market({"amenity": "marketplace"}, "Mata Mandir Marg"))
        self.assertFalse(main._is_agricultural_market({"amenity": "marketplace"}, "Shree Shiv Sanatan Dharm Mandir"))

    def test_rejects_mandi_road_names(self):
        self.assertFalse(main._is_agricultural_market({"amenity": "marketplace"}, "Mandi Marg"))
        self.assertFalse(main._is_agricultural_market({"marketplace": "wholesale", "highway": "tertiary"}, "Mandi Road"))

    def test_rejects_places_of_worship_and_religious_buildings(self):
        self.assertFalse(main._is_agricultural_market({"amenity": "place_of_worship", "religion": "hindu"}, "Local Mandi"))
        self.assertFalse(main._is_agricultural_market({"building": "temple"}, "Sabzi Mandi Temple"))

    def test_rejects_generic_marketplace_without_agricultural_evidence(self):
        self.assertFalse(main._is_agricultural_market({"amenity": "marketplace"}, "City Centre Market"))

    def test_rejects_highway_even_if_it_has_mandi_in_name(self):
        self.assertFalse(main._is_agricultural_market({"highway": "residential"}, "Azadpur Mandi Road"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
