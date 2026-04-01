/**
 * In-memory store for all drawn features and their Leaflet layer references.
 */
export class FeatureStore {
  constructor() {
    this._features = [];   // { feature, layer }
    this._results  = [];   // processed result features (from server)
    this._listeners = [];
  }

  add(feature, layer) {
    this._features.push({ feature, layer });
    this._notify();
  }

  remove(layer) {
    this._features = this._features.filter(e => e.layer !== layer);
    this._notify();
  }

  clear() {
    const layers = this._features.map(e => e.layer);
    this._features = [];
    this._results = [];
    this._notify();
    return layers;
  }

  setResults(features) {
    this._results = features;
    this._notify();
  }

  getInputFeatures() {
    return this._features.map(e => e.feature);
  }

  getResults() { return this._results; }

  counts() {
    const roads = this._features.filter(e => e.feature.properties.feature_type === 'road').length;
    const parks = this._features.filter(e => e.feature.properties.feature_type === 'park').length;
    const blocks = this._results.filter(f => f.properties.feature_type === 'block').length;
    return { roads, parks, blocks };
  }

  toFeatureCollection() {
    return {
      type: 'FeatureCollection',
      features: this.getInputFeatures(),
    };
  }

  onChange(fn) { this._listeners.push(fn); }

  _notify() {
    const c = this.counts();
    this._listeners.forEach(fn => fn(c));
  }

  undo() {
    if (this._features.length === 0) return null;
    const removed = this._features.pop();
    this._notify();
    return removed.layer;
  }
}
