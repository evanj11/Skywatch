"""Hourly weather via Open-Meteo, extended to a multi-day window
(the original notebook was hardcoded to forecast_days=1)."""
import pandas as pd
import openmeteo_requests
import requests_cache
from retry_requests import retry

HOURLY_VARS = [
    "temperature_2m",
    "cloud_cover",
    "dew_point_2m",
    "surface_pressure",
    "visibility",
    "cloud_cover_high",
    "cloud_cover_mid",
    "cloud_cover_low",
    "precipitation_probability",
    "relative_humidity_2m",
    "is_day",
]


def fetch_hourly_weather(location: dict, forecast_days: int = 7) -> pd.DataFrame:
    """Return an hourly weather DataFrame covering `forecast_days` days ahead."""
    cache_session = requests_cache.CachedSession(".cache", expire_after=3600)
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
    openmeteo = openmeteo_requests.Client(session=retry_session)

    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "hourly": HOURLY_VARS,
        "models": "ncep_gfs_seamless",
        "forecast_days": forecast_days,
    }
    response = openmeteo.weather_api(
        "https://api.open-meteo.com/v1/forecast", params=params
    )[0]

    hourly = response.Hourly()
    data = {
        "date": pd.date_range(
            start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
            end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
            freq=pd.Timedelta(seconds=hourly.Interval()),
            inclusive="left",
        )
    }
    for i, var in enumerate(HOURLY_VARS):
        data[var] = hourly.Variables(i).ValuesAsNumpy()

    return pd.DataFrame(data)


def dew_risk(row_avg_temp: float, row_avg_dew_point: float) -> str:
    """Simple dew-risk classifier from temp/dew-point spread (deg C)."""
    spread = row_avg_temp - row_avg_dew_point
    if spread <= 2:
        return "high"
    elif spread <= 5:
        return "moderate"
    return "low"
