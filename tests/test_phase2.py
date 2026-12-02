import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from data_client import ExchangeInfoCache, validate_klines, validate_markets, validate_ticker
from scenario_history import ScenarioJournal
from time_utils import candle_open_local_time


class ResponseValidationTests(unittest.TestCase):
    def test_missing_ticker_fields_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "lastPrice"):
            validate_ticker({"symbol": "BTCUSDT"})

    def test_unrepresentably_large_ticker_value_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "lastPrice"):
            validate_ticker({"lastPrice": 10**10000})

    def test_empty_klines_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "no candle data"):
            validate_klines([])

    def test_malformed_exchange_symbol_is_rejected_without_type_error(self):
        response = {
            "symbols": [
                {
                    "symbol": "BTCUSDT",
                    "baseAsset": "BTC",
                    "quoteAsset": [],
                    "status": "TRADING",
                }
            ]
        }
        with self.assertRaisesRegex(ValueError, "No supported spot markets"):
            validate_markets(response)


class ExchangeInfoCacheTests(unittest.TestCase):
    def test_exchange_info_and_normalized_symbols_are_cached_for_offline_startup(self):
        exchange_info = {
            "symbols": [
                {
                    "symbol": "BTCUSDT",
                    "baseAsset": "BTC",
                    "quoteAsset": "USDT",
                    "status": "TRADING",
                    "isSpotTradingAllowed": True,
                }
            ]
        }
        markets = [{"symbol": "BTCUSDT", "base": "BTC", "quote": "USDT"}]
        with tempfile.TemporaryDirectory() as directory:
            cache = ExchangeInfoCache(Path(directory))
            cache.save(exchange_info, markets)

            self.assertEqual(cache.load_markets(), markets)
            self.assertTrue((Path(directory) / "exchange-info.json").is_file())
            cached_symbols = json.loads((Path(directory) / "symbols.json").read_text(encoding="utf-8"))
            self.assertEqual(cached_symbols["markets"], markets)


class ScenarioJournalTests(unittest.TestCase):
    def make_scenario(self, as_of, source_time, midpoint=105.0):
        return {
            "as_of": as_of,
            "source_candle_time": source_time,
            "reference_price": 100.0,
            "midpoint": midpoint,
            "lower": 95.0,
            "upper": 110.0,
            "returns": [0.01, -0.02],
            "drift": 0.001,
            "volatility": 0.02,
            "relative_volume": 1.2,
            "sentiment_score": 0.0,
        }

    def test_scenario_is_logged_once_and_evaluated_after_target(self):
        as_of = datetime.fromtimestamp(100_000, timezone.utc)
        target = as_of.timestamp() + 12 * 3600
        candle = {
            "time": target,
            "close_time": target + 1800,
            "open": 104.0,
            "high": 106.0,
            "low": 103.0,
            "close": 104.0,
            "volume": 10.0,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.json"
            journal = ScenarioJournal(path)
            scenario = self.make_scenario(as_of, 99_000.0)
            self.assertTrue(journal.record("BTCUSDT", scenario))
            self.assertFalse(journal.record("BTCUSDT", scenario))
            self.assertEqual(
                journal.resolve_due("BTCUSDT", [candle], datetime.fromtimestamp(target - 1, timezone.utc)),
                0,
            )
            self.assertEqual(
                journal.resolve_due("BTCUSDT", [candle], datetime.fromtimestamp(target + 3601, timezone.utc)),
                1,
            )

            restored = ScenarioJournal(path)
            summary = restored.summary()
            self.assertEqual(summary["evaluated"], 1)
            self.assertEqual(summary["hit_rate_percent"], 100.0)
            self.assertAlmostEqual(summary["average_error_percent"], abs(105 - 104) / 104 * 100)

    def test_empty_history_does_not_report_a_zero_hit_rate(self):
        with tempfile.TemporaryDirectory() as directory:
            summary = ScenarioJournal(Path(directory) / "missing.json").summary()
        self.assertEqual(summary["evaluated"], 0)
        self.assertIsNone(summary["hit_rate_percent"])
        self.assertIsNone(summary["average_error_percent"])


class CandleLocalTimeTests(unittest.TestCase):
    def test_open_times_convert_through_both_uk_dst_boundaries(self):
        london = ZoneInfo("Europe/London")
        spring_before = candle_open_local_time(
            datetime(2026, 3, 29, 0, 30, tzinfo=timezone.utc).timestamp(),
            london,
        )
        spring_after = candle_open_local_time(
            datetime(2026, 3, 29, 1, 30, tzinfo=timezone.utc).timestamp(),
            london,
        )
        fall_before = candle_open_local_time(
            datetime(2026, 10, 25, 0, 30, tzinfo=timezone.utc).timestamp(),
            london,
        )
        fall_after = candle_open_local_time(
            datetime(2026, 10, 25, 1, 30, tzinfo=timezone.utc).timestamp(),
            london,
        )

        self.assertEqual((spring_before.hour, spring_before.utcoffset().total_seconds()), (0, 0))
        self.assertEqual((spring_after.hour, spring_after.utcoffset().total_seconds()), (2, 3600))
        self.assertEqual((fall_before.hour, fall_before.utcoffset().total_seconds()), (1, 3600))
        self.assertEqual((fall_after.hour, fall_after.utcoffset().total_seconds()), (1, 0))
        self.assertEqual(spring_after.astimezone(timezone.utc).hour, 1)


if __name__ == "__main__":
    unittest.main()
