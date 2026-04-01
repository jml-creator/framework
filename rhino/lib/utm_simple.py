"""
Minimal pure-Python UTM projection (no pyproj required).
Works in Rhino's IronPython 2.7 environment.

Based on: Karney (2011) "Transverse Mercator with an accuracy of a few nanometers"
Simplified to < 0.01m accuracy for urban design scale (< 100km from zone center).

Usage:
    from utm_simple import wgs84_to_utm, utm_to_wgs84, utm_zone_from_lon

    zone, is_north = utm_zone_from_lon(126.978, 37.566)
    x, y = wgs84_to_utm(126.978, 37.566, zone, is_north)
    lon, lat = utm_to_wgs84(x, y, zone, is_north)
"""
import math

# WGS84 constants
_a  = 6378137.0          # semi-major axis (m)
_f  = 1 / 298.257223563  # flattening
_b  = _a * (1 - _f)
_e2 = 2*_f - _f*_f       # eccentricity squared
_e  = math.sqrt(_e2)
_k0 = 0.9996             # scale factor
_E0 = 500000.0           # false easting
_N0_south = 10000000.0   # false northing (southern hemisphere)

_n  = _f / (2 - _f)
_A  = _a / (1 + _n) * (1 + _n**2/4 + _n**4/64)
_alpha = [
    0,
    _n/2 - 2*_n**2/3 + 5*_n**3/16,
    13*_n**2/48 - 3*_n**3/5,
    61*_n**3/240,
]
_beta = [
    0,
    -_n/2 + 2*_n**2/3 - 37*_n**3/96,
    -_n**2/48 - _n**3/15,
    -17*_n**3/360,
]
_delta = [
    0,
    2*_n - 2*_n**2/3 - 2*_n**3,
    7*_n**2/3 - 8*_n**3/5,
    56*_n**3/15,
]


def utm_zone_from_lon(lon, lat):
    """Return (zone_number, is_north) for a given WGS84 lon/lat."""
    zone = int((lon + 180) / 6) + 1
    is_north = lat >= 0
    return zone, is_north


def wgs84_to_utm(lon, lat, zone, is_north):
    """Convert WGS84 degrees to UTM x, y (meters)."""
    lon_rad = math.radians(lon)
    lat_rad = math.radians(lat)
    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)

    t = math.sinh(math.atanh(math.sin(lat_rad))
                  - 2*math.sqrt(_n)/(1+_n) * math.atanh(2*math.sqrt(_n)*math.sin(lat_rad)/(1+_n)))
    xi_p  = math.atan2(t, math.cos(lon_rad - lon0_rad))
    eta_p = math.atanh(math.sin(lon_rad - lon0_rad) / math.sqrt(1 + t**2))

    xi  = xi_p  + sum(_alpha[j] * math.sin(2*j*xi_p) * math.cosh(2*j*eta_p) for j in range(1, 4))
    eta = eta_p + sum(_alpha[j] * math.cos(2*j*xi_p) * math.sinh(2*j*eta_p) for j in range(1, 4))

    x = _E0 + _k0 * _A * eta
    y = _k0 * _A * xi
    if not is_north:
        y += _N0_south
    return x, y


def utm_to_wgs84(x, y_in, zone, is_north):
    """Convert UTM x, y (meters) back to WGS84 lon, lat degrees."""
    y = y_in if is_north else y_in - _N0_south
    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)

    xi  = y  / (_k0 * _A)
    eta = (x - _E0) / (_k0 * _A)

    xi_p  = xi  + sum(_beta[j] * math.sin(2*j*xi) * math.cosh(2*j*eta) for j in range(1, 4))
    eta_p = eta + sum(_beta[j] * math.cos(2*j*xi) * math.sinh(2*j*eta) for j in range(1, 4))

    chi = math.asin(math.sin(xi_p) / math.cosh(eta_p))
    lat_rad = chi + sum(_delta[j] * math.sin(2*j*chi) for j in range(1, 4))

    lon_rad = lon0_rad + math.atan2(math.sinh(eta_p), math.cos(xi_p))
    return math.degrees(lon_rad), math.degrees(lat_rad)


def coords_wgs84_to_utm(coords, zone, is_north):
    """Convert a list of [lon, lat] to list of (x, y) in UTM."""
    return [wgs84_to_utm(lon, lat, zone, is_north) for lon, lat in coords]
