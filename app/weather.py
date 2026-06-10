"""
weather.py
----------
A CLI weather application that accepts a city name and a future date,
then prints:
  1. The current weather conditions in that city.
  2. The forecast weather conditions for the requested future date.

Requirements:
  - OPENWEATHER_API_KEY environment variable must be set.
    Get a free key at https://openweathermap.org/api

Usage:
  python weather.py <city> <YYYY-MM-DD>

Example:
  python weather.py "Tel Aviv" 2024-12-25
"""

import sys
import os
import requests
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_URL_CURRENT  = "https://api.openweathermap.org/data/2.5/weather"
BASE_URL_FORECAST = "https://api.openweathermap.org/data/2.5/forecast"
UNITS = "metric"          # Use "imperial" for Fahrenheit


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_api_key() -> str:
    """Read the OpenWeatherMap API key from the environment."""
    key = os.getenv("OPENWEATHER_API_KEY", "")
    if not key:
        print("ERROR: OPENWEATHER_API_KEY environment variable is not set.")
        sys.exit(1)
    return key


def parse_date(date_str: str) -> datetime:
    """Parse a YYYY-MM-DD string into a datetime object (UTC midnight)."""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        print(f"ERROR: Invalid date format '{date_str}'. Expected YYYY-MM-DD.")
        sys.exit(1)


def degrees_to_compass(degrees: float) -> str:
    """Convert a wind direction in degrees to a compass label."""
    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = round(degrees / 45) % 8
    return directions[idx]


def format_weather_block(data: dict) -> str:
    """
    Format a single weather data block (from /weather or /forecast) into a
    human-readable string.

    Parameters
    ----------
    data : dict
        A dict that conforms to the OpenWeatherMap 'weather list item' schema.

    Returns
    -------
    str
        Multi-line formatted weather summary.
    """
    desc        = data["weather"][0]["description"].capitalize()
    temp        = data["main"]["temp"]
    feels_like  = data["main"]["feels_like"]
    humidity    = data["main"]["humidity"]
    wind_speed  = data["wind"]["speed"]
    wind_deg    = data["wind"].get("deg", 0)
    wind_dir    = degrees_to_compass(wind_deg)
    visibility  = data.get("visibility", "N/A")
    if isinstance(visibility, int):
        visibility = f"{visibility / 1000:.1f} km"

    return (
        f"  Condition  : {desc}\n"
        f"  Temperature: {temp:.1f}°C (feels like {feels_like:.1f}°C)\n"
        f"  Humidity   : {humidity}%\n"
        f"  Wind       : {wind_speed} m/s {wind_dir}\n"
        f"  Visibility : {visibility}"
    )


# ---------------------------------------------------------------------------
# API calls
# ---------------------------------------------------------------------------

def fetch_current_weather(city: str, api_key: str) -> dict:
    """
    Fetch current weather for *city* from the OpenWeatherMap current-weather
    endpoint.

    Parameters
    ----------
    city    : str  – City name (e.g. "London" or "Tel Aviv,IL")
    api_key : str  – Valid OpenWeatherMap API key

    Returns
    -------
    dict – Raw JSON response from the API
    """
    params = {"q": city, "appid": api_key, "units": UNITS}
    response = requests.get(BASE_URL_CURRENT, params=params, timeout=10)

    if response.status_code == 404:
        print(f"ERROR: City '{city}' not found. Check the spelling and try again.")
        sys.exit(1)
    if response.status_code == 401:
        print("ERROR: Invalid API key. Check your OPENWEATHER_API_KEY.")
        sys.exit(1)
    response.raise_for_status()
    return response.json()


def fetch_forecast(city: str, api_key: str) -> list[dict]:
    """
    Fetch the 5-day / 3-hour forecast for *city*.

    OpenWeatherMap's free tier returns forecasts in 3-hour steps up to 5 days
    ahead.  This function returns the raw list of forecast items.

    Parameters
    ----------
    city    : str  – City name
    api_key : str  – Valid OpenWeatherMap API key

    Returns
    -------
    list[dict] – List of forecast items (each covering a 3-hour window)
    """
    params = {"q": city, "appid": api_key, "units": UNITS, "cnt": 40}
    response = requests.get(BASE_URL_FORECAST, params=params, timeout=10)

    if response.status_code == 404:
        print(f"ERROR: City '{city}' not found.")
        sys.exit(1)
    response.raise_for_status()
    return response.json().get("list", [])


def find_forecast_for_date(forecast_list: list[dict], target: datetime) -> dict | None:
    """
    Search the forecast list for an entry whose timestamp falls on *target* date.

    The forecast endpoint returns timestamps in UTC.  We match on calendar date
    (year / month / day) and prefer the midday entry (12:00) when available,
    falling back to the first matching entry.

    Parameters
    ----------
    forecast_list : list[dict] – Items returned by fetch_forecast()
    target        : datetime   – The desired date (UTC, time ignored)

    Returns
    -------
    dict | None – The best-match forecast item, or None if no match exists
    """
    matches = [
        item for item in forecast_list
        if datetime.fromtimestamp(item["dt"], tz=timezone.utc).date() == target.date()
    ]

    if not matches:
        return None

    # Prefer the entry closest to noon (12:00 UTC)
    def noon_distance(item: dict) -> int:
        dt = datetime.fromtimestamp(item["dt"], tz=timezone.utc)
        return abs(dt.hour - 12)

    return min(matches, key=noon_distance)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Parse arguments, call the API, and print results."""
    if len(sys.argv) != 3:
        print("Usage: python weather.py <city> <YYYY-MM-DD>")
        print('Example: python weather.py "Tel Aviv" 2024-12-25')
        sys.exit(1)

    city       = sys.argv[1]
    date_str   = sys.argv[2]
    target_dt  = parse_date(date_str)
    api_key    = get_api_key()
    today      = datetime.now(tz=timezone.utc)

    # ── Validate: target date must be in the future ──────────────────────────
    if target_dt.date() <= today.date():
        print("ERROR: The date must be a future date (after today).")
        sys.exit(1)

    # ── Validate: free-tier forecast only covers 5 days ──────────────────────
    delta_days = (target_dt.date() - today.date()).days
    if delta_days > 5:
        print(
            f"WARNING: OpenWeatherMap's free tier only supports forecasts up to "
            f"5 days ahead.  You requested {delta_days} days into the future.\n"
            f"Showing the furthest available forecast instead."
        )

    # ── Current weather ───────────────────────────────────────────────────────
    print(f"\n{'='*50}")
    print(f"  Current weather in {city.title()}")
    print(f"  As of: {today.strftime('%Y-%m-%d %H:%M UTC')}")
    print(f"{'='*50}")
    current = fetch_current_weather(city, api_key)
    print(format_weather_block(current))

    # ── Forecast ──────────────────────────────────────────────────────────────
    print(f"\n{'='*50}")
    print(f"  Forecast for {city.title()} on {date_str}")
    print(f"{'='*50}")
    forecast_list = fetch_forecast(city, api_key)

    if not forecast_list:
        print("  No forecast data available.")
        sys.exit(0)

    forecast_item = find_forecast_for_date(forecast_list, target_dt)

    if forecast_item is None:
        # Date is beyond the 5-day window – show the last available entry
        forecast_item = forecast_list[-1]
        last_dt = datetime.fromtimestamp(forecast_item["dt"], tz=timezone.utc)
        print(f"  (Exact date unavailable – showing closest: {last_dt.strftime('%Y-%m-%d')})")

    print(format_weather_block(forecast_item))
    print()


if __name__ == "__main__":
    main()
