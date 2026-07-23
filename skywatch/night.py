"""Per-night astronomical report: twilight times, moon info, weather stats
for the dark-sky window. Cleaned-up/multi-night version of the notebook's
NightReport() (which produced an awkward 2-row DataFrame for a single night)."""
import math
import pandas as pd
import astropy.units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation
from pytz import timezone as pytz_timezone, utc as pytz_utc
from astroplan import Observer

from .weather import dew_risk


def build_observer(location: dict, sample_weather_row: pd.Series | None = None) -> Observer:
    earth_loc = EarthLocation.from_geodetic(
        lon=location["longitude"] * u.deg,
        lat=location["latitude"] * u.deg,
        height=location["elevation_m"] * u.m,
    )
    kwargs = dict(
        name=location["name"],
        location=earth_loc,
        timezone=pytz_timezone(location["timezone"]),
    )
    if sample_weather_row is not None:
        kwargs.update(
            pressure=sample_weather_row["surface_pressure"] * u.mbar,
            relative_humidity=sample_weather_row["relative_humidity_2m"],
            temperature=sample_weather_row["temperature_2m"] * u.deg_C,
        )
    return Observer(**kwargs)


def _weather_window_stats(weather_df: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> dict:
    window = weather_df[(weather_df["date"] >= start) & (weather_df["date"] <= end)]
    if window.empty:
        return {}

    def _safe(value):
        """NaN/inf are invalid JSON tokens — Open-Meteo occasionally has gaps
        for far-out forecast hours, which propagate to NaN here. Convert to
        None (-> JSON null) instead of writing an unparseable file."""
        try:
            f = float(value)
        except (TypeError, ValueError):
            return None
        return f if math.isfinite(f) else None

    stats = {}
    for col in ["cloud_cover", "cloud_cover_low", "cloud_cover_high", "visibility",
                "precipitation_probability", "relative_humidity_2m"]:
        stats[f"{col}_avg"] = _safe(window[col].mean())
        stats[f"{col}_max"] = _safe(window[col].max())
        stats[f"{col}_min"] = _safe(window[col].min())
    stats["temperature_2m_avg"] = _safe(window["temperature_2m"].mean())
    stats["dew_point_2m_avg"] = _safe(window["dew_point_2m"].mean())
    if stats["temperature_2m_avg"] is not None and stats["dew_point_2m_avg"] is not None:
        stats["dew_risk"] = dew_risk(stats["temperature_2m_avg"], stats["dew_point_2m_avg"])
    else:
        stats["dew_risk"] = None
    return stats


def nightly_reports(observer: Observer, weather_df: pd.DataFrame, n_nights: int = 7) -> list[dict]:
    """Build one report per night, starting from the upcoming night."""
    reports = []
    now = Time.now()

    for d in range(n_nights):
        anchor = now + d * u.day
        sunset = observer.sun_set_time(anchor, which="next")
        sunrise = observer.sun_rise_time(sunset, which="next")
        civil_start = observer.twilight_evening_civil(anchor, which="next")
        nautical_start = observer.twilight_evening_nautical(anchor, which="next")
        astro_start = observer.twilight_evening_astronomical(anchor, which="next")
        astro_end = observer.twilight_morning_astronomical(sunset, which="next")
        nautical_end = observer.twilight_morning_nautical(sunset, which="next")
        civil_end = observer.twilight_morning_civil(sunset, which="next")

        moon_phase = float(observer.moon_phase(sunset).to(u.rad).value)
        moon_illumination = float(observer.moon_illumination(sunset))
        moonrise = observer.moon_rise_time(sunset, which="nearest")
        moonset = observer.moon_set_time(sunset, which="nearest")

        weather_stats = _weather_window_stats(
            weather_df,
            pd.Timestamp(sunset.utc.iso, tz="UTC"),
            pd.Timestamp(sunrise.utc.iso, tz="UTC"),
        )

        local_evening_date = sunset.datetime.replace(tzinfo=pytz_utc).astimezone(observer.timezone).date()

        reports.append({
            "night_of": local_evening_date.isoformat(),
            "sunset_utc": sunset.utc.iso,
            "sunrise_utc": sunrise.utc.iso,
            "astronomical_dark_start_utc": astro_start.utc.iso,
            "astronomical_dark_end_utc": astro_end.utc.iso,
            "nautical_twilight_start_utc": nautical_start.utc.iso,
            "nautical_twilight_end_utc": nautical_end.utc.iso,
            "civil_twilight_start_utc": civil_start.utc.iso,
            "civil_twilight_end_utc": civil_end.utc.iso,
            "moon_phase_rad": moon_phase,
            "moon_illumination_pct": round(moon_illumination * 100, 1),
            "moonrise_utc": moonrise.utc.iso,
            "moonset_utc": moonset.utc.iso,
            "dark_window_start_utc": astro_start.utc.iso,
            "dark_window_end_utc": astro_end.utc.iso,
            **weather_stats,
        })

    return reports
