"""Target visibility: altitude/azimuth over the dark-sky window, transit time,
hours above a usable-altitude threshold, and angular separation from the moon."""
import numpy as np
import astropy.units as u
from astropy.time import Time
from astropy.coordinates import SkyCoord, get_body, AltAz
from astroplan import FixedTarget, Observer
from dataclasses import dataclass, field


@dataclass
class Target:
    name: str
    ra_deg: float
    dec_deg: float
    obj_type: str = "DSO"
    size_arcmin: float = 20.0   # approx major-axis apparent size, for framing/FOV fit
    ha_dominant: bool = False  # True if most of the target's signal is H-alpha
    # (matters for an unmodified camera — see gear.py)

    def fixed_target(self) -> FixedTarget:
        return FixedTarget(coord=SkyCoord(ra=self.ra_deg * u.deg, dec=self.dec_deg * u.deg), name=self.name)


# A starter watchlist. Extend/replace with your own targets (RA/Dec in degrees,
# easy to pull from SIMBAD, Stellarium, or a Telescopius export).
# size_arcmin is the approximate major-axis apparent size (for framing/FOV fit).
DEFAULT_WATCHLIST = [
    Target("M31 - Andromeda Galaxy", 10.6847, 41.269, "galaxy", size_arcmin=178, ha_dominant=False),
    Target("M42 - Orion Nebula", 83.8221, -5.3911, "nebula", size_arcmin=85, ha_dominant=False),
    Target("M45 - Pleiades", 56.75, 24.1167, "cluster", size_arcmin=110, ha_dominant=False),
    Target("M13 - Hercules Cluster", 250.4234, 36.4613, "cluster", size_arcmin=20, ha_dominant=False),
    Target("M27 - Dumbbell Nebula", 299.9014, 22.7211, "nebula", size_arcmin=8, ha_dominant=False),
    Target("M51 - Whirlpool Galaxy", 202.4696, 47.1952, "galaxy", size_arcmin=11, ha_dominant=False),
    Target("NGC 7000 - North America Nebula", 314.7, 44.3167, "nebula", size_arcmin=120, ha_dominant=True),
    Target("M33 - Triangulum Galaxy", 23.4621, 30.6599, "galaxy", size_arcmin=61, ha_dominant=False),
]

ALTITUDE_USABLE_THRESHOLD_DEG = 30.0


def target_visibility(target: Target, observer: Observer, dark_start_iso: str, dark_end_iso: str,
                       n_samples: int = 30) -> dict:
    """Altitude curve + transit + hours-above-threshold + moon separation
    for one target across one night's dark window."""
    t0 = Time(dark_start_iso)
    t1 = Time(dark_end_iso)
    times = t0 + (t1 - t0) * np.linspace(0, 1, n_samples)

    altaz_frame = AltAz(obstime=times, location=observer.location)
    coord = target.fixed_target().coord
    altaz = coord.transform_to(altaz_frame)
    altitudes = altaz.alt.deg

    moon = get_body("moon", times, location=observer.location)
    moon_altaz = moon.transform_to(altaz_frame)
    separations = coord.separation(moon).deg  # constant per-time moon-target angular sep

    transit_idx = int(np.argmax(altitudes))
    hours_above = float(np.sum(altitudes > ALTITUDE_USABLE_THRESHOLD_DEG) / n_samples * (t1 - t0).to(u.hour).value)

    return {
        "target": target.name,
        "type": target.obj_type,
        "size_arcmin": target.size_arcmin,
        "ha_dominant": target.ha_dominant,
        "max_altitude_deg": round(float(altitudes.max()), 1),
        "transit_time_utc": times[transit_idx].utc.iso,
        "hours_above_30deg": round(hours_above, 2),
        "in_season": bool(altitudes.max() > ALTITUDE_USABLE_THRESHOLD_DEG),
        "moon_separation_deg": round(float(separations.mean()), 1),
        "moon_interference": _moon_interference(separations.mean(), moon_altaz.alt.deg.mean()),
    }


def _moon_interference(separation_deg: float, moon_alt_deg: float) -> str:
    """Rough heuristic: moon below horizon -> none; otherwise scale by separation."""
    if moon_alt_deg < 0:
        return "none"
    if separation_deg > 90:
        return "low"
    if separation_deg > 45:
        return "moderate"
    return "high"
