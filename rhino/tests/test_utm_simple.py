"""Tests for utm_simple.py — pure Python, no Rhino required."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))

from utm_simple import wgs84_to_utm, utm_to_wgs84, utm_zone_from_lon


# Seoul reference point: 126.978°E, 37.566°N — UTM Zone 52N
LON, LAT = 126.978, 37.566


def test_zone_detection_seoul():
    zone, is_north = utm_zone_from_lon(LON, LAT)
    assert zone == 52
    assert is_north is True


def test_zone_southern_hemisphere():
    _, is_north = utm_zone_from_lon(150.0, -33.86)  # Sydney
    assert is_north is False


def test_roundtrip_accuracy():
    zone, is_north = utm_zone_from_lon(LON, LAT)
    x, y = wgs84_to_utm(LON, LAT, zone, is_north)
    lon2, lat2 = utm_to_wgs84(x, y, zone, is_north)
    assert abs(lon2 - LON) < 1e-6
    assert abs(lat2 - LAT) < 1e-6


def test_utm_easting_in_valid_range():
    """UTM easting should be 100km–900km (false easting 500km)."""
    zone, is_north = utm_zone_from_lon(LON, LAT)
    x, _ = wgs84_to_utm(LON, LAT, zone, is_north)
    assert 100_000 < x < 900_000


def test_utm_northing_positive_northern():
    zone, is_north = utm_zone_from_lon(LON, LAT)
    _, y = wgs84_to_utm(LON, LAT, zone, is_north)
    assert y > 0


def test_multiple_cities_roundtrip():
    cities = [
        (126.978, 37.566),   # Seoul
        (139.691, 35.689),   # Tokyo
        (2.352, 48.856),     # Paris
        (-74.006, 40.712),   # New York
        (151.209, -33.868),  # Sydney
    ]
    for lon, lat in cities:
        zone, is_north = utm_zone_from_lon(lon, lat)
        x, y = wgs84_to_utm(lon, lat, zone, is_north)
        lon2, lat2 = utm_to_wgs84(x, y, zone, is_north)
        assert abs(lon2 - lon) < 1e-5, f"lon roundtrip failed for {lon},{lat}"
        assert abs(lat2 - lat) < 1e-5, f"lat roundtrip failed for {lon},{lat}"
