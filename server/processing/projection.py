"""
WGS84 ↔ local UTM projection helpers.
Auto-detects UTM zone from geometry centroid.
"""
from pyproj import Transformer, CRS
from shapely.geometry import shape, mapping
from shapely.ops import transform as shapely_transform


def _utm_zone_from_lon(lon: float) -> int:
    return int((lon + 180) / 6) + 1


def get_utm_crs(features: list) -> CRS:
    """Derive best-fit UTM CRS from the centroid of all input features."""
    lons, lats = [], []
    for f in features:
        geom = shape(f['geometry'])
        c = geom.centroid
        lons.append(c.x)
        lats.append(c.y)

    mean_lon = sum(lons) / len(lons)
    mean_lat = sum(lats) / len(lats)
    zone = _utm_zone_from_lon(mean_lon)
    hemisphere = 'north' if mean_lat >= 0 else 'south'
    return CRS.from_dict({'proj': 'utm', 'zone': zone, 'ellps': 'WGS84',
                          'south': hemisphere == 'south'})


def project_feature(feature: dict, transformer: Transformer) -> dict:
    """Return a new feature with projected coordinates."""
    geom = shape(feature['geometry'])
    projected = shapely_transform(transformer.transform, geom)
    return {**feature, 'geometry': mapping(projected)}


def project_geometry(geom, transformer: Transformer):
    """Project a Shapely geometry using the given transformer."""
    return shapely_transform(transformer.transform, geom)


def make_transformers(utm_crs: CRS):
    """Return (wgs84_to_utm, utm_to_wgs84) transformers."""
    wgs84 = CRS.from_epsg(4326)
    to_utm   = Transformer.from_crs(wgs84, utm_crs, always_xy=True)
    from_utm = Transformer.from_crs(utm_crs, wgs84, always_xy=True)
    return to_utm, from_utm
