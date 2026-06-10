"""
test_weather.py
---------------
Unit tests for weather.py helper functions.

Run with:
  pytest app/test_weather.py -v

These tests use mocking to avoid real API calls, so no API key is needed
when running the CI pipeline.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

# Make sure we can import from the same package
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from weather import (
    degrees_to_compass,
    format_weather_block,
    find_forecast_for_date,
    parse_date,
)


# ---------------------------------------------------------------------------
# degrees_to_compass
# ---------------------------------------------------------------------------

class TestDegreesToCompass:
    def test_north(self):
        assert degrees_to_compass(0) == "N"
        assert degrees_to_compass(360) == "N"

    def test_east(self):
        assert degrees_to_compass(90) == "E"

    def test_south(self):
        assert degrees_to_compass(180) == "S"

    def test_west(self):
        assert degrees_to_compass(270) == "W"

    def test_northeast(self):
        assert degrees_to_compass(45) == "NE"

    def test_southwest(self):
        assert degrees_to_compass(225) == "SW"


# ---------------------------------------------------------------------------
# parse_date
# ---------------------------------------------------------------------------

class TestParseDate:
    def test_valid_date(self):
        dt = parse_date("2025-06-15")
        assert dt.year == 2025
        assert dt.month == 6
        assert dt.day == 15

    def test_invalid_format_exits(self):
        with pytest.raises(SystemExit):
            parse_date("15-06-2025")

    def test_invalid_string_exits(self):
        with pytest.raises(SystemExit):
            parse_date("not-a-date")


# ---------------------------------------------------------------------------
# format_weather_block
# ---------------------------------------------------------------------------

MOCK_WEATHER_DATA = {
    "weather": [{"description": "clear sky"}],
    "main": {
        "temp": 25.0,
        "feels_like": 24.0,
        "humidity": 60,
    },
    "wind": {"speed": 5.0, "deg": 90},
    "visibility": 10000,
}


class TestFormatWeatherBlock:
    def test_contains_temperature(self):
        result = format_weather_block(MOCK_WEATHER_DATA)
        assert "25.0°C" in result

    def test_contains_humidity(self):
        result = format_weather_block(MOCK_WEATHER_DATA)
        assert "60%" in result

    def test_contains_condition(self):
        result = format_weather_block(MOCK_WEATHER_DATA)
        assert "Clear sky" in result

    def test_visibility_converted_to_km(self):
        result = format_weather_block(MOCK_WEATHER_DATA)
        assert "10.0 km" in result

    def test_no_visibility_key(self):
        data = dict(MOCK_WEATHER_DATA)
        del data["visibility"]
        result = format_weather_block(data)
        assert "N/A" in result


# ---------------------------------------------------------------------------
# find_forecast_for_date
# ---------------------------------------------------------------------------

def _make_forecast_item(hour_utc: int, day_offset: int = 1) -> dict:
    """Helper: create a minimal forecast item dict at a given UTC hour."""
    base = datetime(2025, 6, 16, hour_utc, 0, 0, tzinfo=timezone.utc)
    # Add day_offset days
    from datetime import timedelta
    dt = base + timedelta(days=day_offset - 1)
    return {
        "dt": int(dt.timestamp()),
        "weather": [{"description": "partly cloudy"}],
        "main": {"temp": 22.0, "feels_like": 21.0, "humidity": 55},
        "wind": {"speed": 3.0, "deg": 180},
    }


class TestFindForecastForDate:
    def _target(self, day_offset: int = 1) -> datetime:
        from datetime import timedelta
        return datetime(2025, 6, 16, tzinfo=timezone.utc) + timedelta(days=day_offset - 1)

    def test_returns_none_when_no_match(self):
        items = [_make_forecast_item(9, day_offset=3)]
        target = self._target(day_offset=1)
        assert find_forecast_for_date(items, target) is None

    def test_returns_item_for_matching_date(self):
        items = [_make_forecast_item(9, day_offset=1)]
        target = self._target(day_offset=1)
        result = find_forecast_for_date(items, target)
        assert result is not None

    def test_prefers_noon_entry(self):
        """When multiple entries match the date, the one closest to 12:00 UTC wins."""
        items = [
            _make_forecast_item(3,  day_offset=1),   # 03:00
            _make_forecast_item(12, day_offset=1),   # 12:00  ← should win
            _make_forecast_item(21, day_offset=1),   # 21:00
        ]
        target = self._target(day_offset=1)
        result = find_forecast_for_date(items, target)
        result_dt = datetime.fromtimestamp(result["dt"], tz=timezone.utc)
        assert result_dt.hour == 12
