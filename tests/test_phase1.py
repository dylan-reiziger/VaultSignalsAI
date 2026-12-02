import json
import unittest
from datetime import datetime, timezone
from email.message import Message
from urllib.error import HTTPError, URLError

from data_client import BinanceDataClient, BINANCE_FALLBACK_HOST
from indicators import relative_volume
from scenario import calculate_scenario, completed_candles
from vaultsignals_desktop import MarketSignalApp


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")
        self.headers = {"X-MBX-USED-WEIGHT-1M": "4"}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return self.payload


def build_candles(count=30):
    candles = []
    for index in range(count):
        close = 100 + index * 0.2
        candles.append(
            {
                "time": index * 3600.0,
                "open": close - 0.1,
                "high": close + 0.2,
                "low": close - 0.2,
                "close": close,
                "volume": 100 + index,
                "close_time": index * 3600.0 + 3599,
            }
        )
    return candles


class RelativeVolumeTests(unittest.TestCase):
    def test_compares_recent_average_with_previous_equal_period(self):
        candles = [{"volume": 10.0} for _ in range(24)]
        candles.extend({"volume": 20.0} for _ in range(24))
        self.assertEqual(relative_volume(candles), 2.0)

    def test_requires_full_baseline_and_recent_period(self):
        self.assertIsNone(relative_volume([{"volume": 1.0} for _ in range(47)]))

    def test_zero_baseline_is_unavailable(self):
        candles = [{"volume": 0.0} for _ in range(24)]
        candles.extend({"volume": 10.0} for _ in range(24))
        self.assertIsNone(relative_volume(candles))


class CompletedCandleScenarioTests(unittest.TestCase):
    def test_unfinished_candle_does_not_change_scenario_or_relative_volume(self):
        now = datetime.fromtimestamp(30 * 3600 + 100, timezone.utc)
        closed = build_candles()
        developing = {
            "time": 30 * 3600.0,
            "open": 106.0,
            "high": 10000.0,
            "low": 1.0,
            "close": 9000.0,
            "volume": 1_000_000.0,
            "close_time": 30 * 3600.0 + 3599,
        }

        self.assertEqual(len(completed_candles(closed + [developing], now)), len(closed))
        actual_relative_volume = relative_volume(
            completed_candles(closed + [developing], now),
            period=12,
        )
        self.assertEqual(actual_relative_volume, relative_volume(closed, period=12))
        actual = calculate_scenario(closed + [developing], latest_price=106.0, as_of=now)
        expected = calculate_scenario(closed, latest_price=106.0, as_of=now)
        self.assertEqual(actual, expected)

    def test_candle_is_included_only_after_its_close_time(self):
        candle = {"close_time": 100.0}
        self.assertEqual(completed_candles([candle], datetime.fromtimestamp(100, timezone.utc)), [])
        self.assertEqual(completed_candles([candle], datetime.fromtimestamp(101, timezone.utc)), [candle])


class BinanceFallbackTests(unittest.TestCase):
    def test_451_switches_to_fallback_host(self):
        requested_hosts = []

        def opener(request, timeout):
            requested_hosts.append(request.full_url.split("/")[2])
            if len(requested_hosts) == 1:
                raise HTTPError(request.full_url, 451, "Unavailable", Message(), None)
            return FakeResponse({"ok": True})

        client = BinanceDataClient(max_attempts=1, opener=opener, sleep=lambda _delay: None)
        self.assertEqual(client.fetch_json("https://api.binance.com/api/v3/exchangeInfo"), {"ok": True})
        self.assertEqual(requested_hosts, ["api.binance.com", BINANCE_FALLBACK_HOST])

    def test_rate_limit_retries_with_retry_after(self):
        for status in (418, 429):
            with self.subTest(status=status):
                requested = []
                delays = []

                def opener(request, timeout):
                    requested.append(request.full_url)
                    if len(requested) == 1:
                        headers = Message()
                        headers["Retry-After"] = "0"
                        raise HTTPError(request.full_url, status, "Rate limited", headers, None)
                    return FakeResponse({"ok": True})

                client = BinanceDataClient(max_attempts=2, opener=opener, sleep=delays.append)
                self.assertEqual(client.fetch_json("https://api.binance.com/api/v3/ticker/24hr"), {"ok": True})
                self.assertEqual(len(requested), 2)
                self.assertEqual(delays, [0.0])

    def test_connection_failure_uses_fallback_host(self):
        requested_hosts = []

        def opener(request, timeout):
            requested_hosts.append(request.full_url.split("/")[2])
            if len(requested_hosts) == 1:
                raise URLError("blocked")
            return FakeResponse({"ok": True})

        client = BinanceDataClient(max_attempts=1, opener=opener, sleep=lambda _delay: None)
        self.assertEqual(client.fetch_json("https://api.binance.com/api/v3/klines"), {"ok": True})
        self.assertEqual(requested_hosts, ["api.binance.com", BINANCE_FALLBACK_HOST])


class RelativeVolumeSignalTests(unittest.TestCase):
    def test_relative_volume_thresholds_keep_directional_rules_reachable(self):
        self.assertEqual(MarketSignalApp.compute_signal(-2.0, 0.8)[0], "Bearish")
        self.assertEqual(MarketSignalApp.compute_signal(-2.0, 1.2)[0], "Watch")
        self.assertEqual(MarketSignalApp.compute_signal(2.0, 1.2)[0], "Bullish")
        self.assertEqual(MarketSignalApp.compute_signal(2.0, 0.8)[0], "Watch")


if __name__ == "__main__":
    unittest.main()
