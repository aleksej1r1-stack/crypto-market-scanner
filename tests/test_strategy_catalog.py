import json
import tempfile
import unittest
from pathlib import Path
from strategy_catalog import StrategyCatalogError, get_strategy_profile, load_strategy_catalog

class StrategyCatalogTests(unittest.TestCase):
    def test_repository_catalog_has_one_active_baseline(self):
        catalog=load_strategy_catalog()
        active=[item for item in catalog["strategies"] if item["status"]=="active"]
        self.assertEqual(catalog["default_strategy_id"],"classic_4h")
        self.assertEqual([item["id"] for item in active],["classic_4h"])
        self.assertTrue(active[0]["enabled"])
        self.assertEqual(active[0]["supported_timeframes"],["4h"])
        self.assertEqual(active[0]["supported_market_modes"],["SPOT"])
    def test_future_strategies_are_visible_but_disabled(self):
        catalog=load_strategy_catalog()
        profiles={item["id"]:item for item in catalog["strategies"]}
        self.assertEqual(set(profiles),{"classic_4h","scalping","intraday","swing"})
        for key in ("scalping","intraday","swing"):
            self.assertEqual(profiles[key]["status"],"planned")
            self.assertFalse(profiles[key]["enabled"])
    def test_lookup_returns_profile_or_none(self):
        catalog=load_strategy_catalog()
        self.assertEqual(get_strategy_profile("classic_4h",catalog)["name"],"Classic 4H")
        self.assertIsNone(get_strategy_profile("unknown",catalog))
    def test_duplicate_ids_are_rejected(self):
        catalog=load_strategy_catalog();catalog["strategies"].append(dict(catalog["strategies"][0]))
        self.assert_invalid(catalog,"Duplicate strategy id")
    def test_planned_strategy_cannot_be_enabled(self):
        catalog=load_strategy_catalog()
        next(x for x in catalog["strategies"] if x["id"]=="scalping")["enabled"]=True
        self.assert_invalid(catalog,"cannot be enabled")
    def test_default_must_be_enabled_and_active(self):
        catalog=load_strategy_catalog();catalog["default_strategy_id"]="swing"
        self.assert_invalid(catalog,"default_strategy_id")
    def test_active_strategy_requires_timeframes_and_modes(self):
        catalog=load_strategy_catalog();catalog["strategies"][0]["supported_timeframes"]=[]
        self.assert_invalid(catalog,"must declare timeframes")
    def test_invalid_market_mode_is_rejected(self):
        catalog=load_strategy_catalog();catalog["strategies"][0]["supported_market_modes"]=["MARGIN"]
        self.assert_invalid(catalog,"market-mode")
    def assert_invalid(self,catalog,message):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"catalog.json";path.write_text(json.dumps(catalog),encoding="utf-8")
            with self.assertRaisesRegex(StrategyCatalogError,message):load_strategy_catalog(path)

if __name__=="__main__":unittest.main()
