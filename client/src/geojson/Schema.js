/**
 * Feature property defaults and validation for road / park features.
 */

export const ROAD_CLASSES = {
  arterial:  { label: '간선도로', width_m: 22, color: '#e74c3c', weight: 5 },
  collector: { label: '집산도로', width_m: 14, color: '#f39c12', weight: 3 },
  local:     { label: '국지도로', width_m: 8,  color: '#f1c40f', weight: 2 },
  lane:      { label: '골목길',   width_m: 5,  color: '#ecf0e1', weight: 1 },
};

export const LAND_USE_STYLES = {
  residential: { color: '#3498db', fillColor: '#3498db', fillOpacity: 0.35, weight: 1.5 },
  commercial:  { color: '#e74c3c', fillColor: '#e74c3c', fillOpacity: 0.35, weight: 1.5 },
  mixed_use:   { color: '#9b59b6', fillColor: '#9b59b6', fillOpacity: 0.35, weight: 1.5 },
  park:        { color: '#27ae60', fillColor: '#27ae60', fillOpacity: 0.40, weight: 1.5 },
};

export const LAND_USE_LABELS = {
  residential: '주거',
  commercial:  '상업',
  mixed_use:   '복합',
  park:        '공원',
};

export function makeRoadFeature(latlngs, roadClass, name = '') {
  return {
    type: 'Feature',
    geometry: {
      type: 'LineString',
      coordinates: latlngs.map(ll => [ll.lng, ll.lat]),
    },
    properties: {
      feature_type: 'road',
      road_class: roadClass,
      width_m: ROAD_CLASSES[roadClass]?.width_m ?? 8,
      name,
    },
  };
}

export function makeParkFeature(latlngs, name = '') {
  const coords = latlngs.map(ll => [ll.lng, ll.lat]);
  if (coords.length > 0 && (coords[0][0] !== coords[coords.length - 1][0] ||
      coords[0][1] !== coords[coords.length - 1][1])) {
    coords.push(coords[0]); // close ring
  }
  return {
    type: 'Feature',
    geometry: {
      type: 'Polygon',
      coordinates: [coords],
    },
    properties: {
      feature_type: 'park',
      name,
    },
  };
}
