/**
 * DrawingManager — wraps leaflet-draw, manages current tool state,
 * and emits drawn features to FeatureStore.
 */
import { ROAD_CLASSES } from '../geojson/Schema.js';
import { makeRoadFeature, makeParkFeature } from '../geojson/Schema.js';

export class DrawingManager {
  /**
   * @param {L.Map} map
   * @param {import('../geojson/FeatureStore.js').FeatureStore} store
   */
  constructor(map, store) {
    this.map = map;
    this.store = store;
    this._currentTool = 'road';
    this._currentRoadClass = 'arterial';
    this._drawHandler = null;

    this._inputLayer = new L.FeatureGroup().addTo(map);
    this._resultLayer = new L.FeatureGroup().addTo(map);

    this._setupDrawControl();
    this._setupEventListeners();
  }

  _setupDrawControl() {
    this._drawControl = new L.Control.Draw({
      edit: { featureGroup: this._inputLayer },
      draw: {
        polygon: {
          shapeOptions: { color: '#27ae60', weight: 2, fillOpacity: 0.2 },
          showArea: true,
          metric: true,
        },
        polyline: {
          shapeOptions: { color: '#e74c3c', weight: 3 },
          metric: true,
          showLength: true,
        },
        rectangle: false,
        circle: false,
        circlemarker: false,
        marker: false,
      },
    });
    this.map.addControl(this._drawControl);
  }

  _setupEventListeners() {
    this.map.on(L.Draw.Event.CREATED, (e) => {
      const { layer, layerType } = e;
      let feature;

      if (layerType === 'polyline') {
        const latlngs = layer.getLatLngs();
        feature = makeRoadFeature(latlngs, this._currentRoadClass);
        const roadInfo = ROAD_CLASSES[this._currentRoadClass];
        layer.setStyle({ color: roadInfo.color, weight: roadInfo.weight + 2 });
        layer.bindTooltip(`${roadInfo.label} (${roadInfo.width_m}m)`, { permanent: false });
      } else if (layerType === 'polygon') {
        const latlngs = layer.getLatLngs()[0];
        feature = makeParkFeature(latlngs);
        layer.setStyle({ color: '#27ae60', fillColor: '#27ae60', fillOpacity: 0.3 });
        layer.bindTooltip('공원', { permanent: false });
      } else {
        return;
      }

      layer.feature = feature;
      this._inputLayer.addLayer(layer);
      this.store.add(feature, layer);
    });

    this.map.on(L.Draw.Event.DELETED, (e) => {
      e.layers.eachLayer(layer => this.store.remove(layer));
    });

    this.map.on(L.Draw.Event.EDITED, (e) => {
      e.layers.eachLayer(layer => {
        if (!layer.feature) return;
        const ft = layer.feature.properties.feature_type;
        if (ft === 'road') {
          layer.feature.geometry.coordinates = layer.getLatLngs()
            .map(ll => [ll.lng, ll.lat]);
        } else if (ft === 'park') {
          layer.feature.geometry.coordinates = [
            layer.getLatLngs()[0].map(ll => [ll.lng, ll.lat])
          ];
        }
      });
    });
  }

  setTool(tool, roadClass = null) {
    this._currentTool = tool;
    if (roadClass) this._currentRoadClass = roadClass;

    // Stop any active draw handler
    if (this._drawHandler) {
      this._drawHandler.disable();
      this._drawHandler = null;
    }

    if (tool === 'road') {
      this._drawHandler = new L.Draw.Polyline(this.map, {
        shapeOptions: {
          color: ROAD_CLASSES[this._currentRoadClass]?.color ?? '#e74c3c',
          weight: 3,
        },
        metric: true,
        showLength: true,
      });
      this._drawHandler.enable();
    } else if (tool === 'park') {
      this._drawHandler = new L.Draw.Polygon(this.map, {
        shapeOptions: { color: '#27ae60', weight: 2, fillOpacity: 0.2 },
        showArea: true,
        metric: true,
      });
      this._drawHandler.enable();
    }
  }

  undo() {
    const layer = this.store.undo();
    if (layer) this._inputLayer.removeLayer(layer);
  }

  clear() {
    const layers = this.store.clear();
    layers.forEach(l => this._inputLayer.removeLayer(l));
    this._resultLayer.clearLayers();
  }

  showResults(features, LAND_USE_STYLES) {
    this._resultLayer.clearLayers();
    features.forEach(f => {
      if (!f.geometry) return;
      const lu = f.properties.land_use || f.properties.feature_type;
      const style = LAND_USE_STYLES[lu] || { color: '#999', fillColor: '#999', fillOpacity: 0.2, weight: 1 };

      let layer;
      if (f.geometry.type === 'Polygon' || f.geometry.type === 'MultiPolygon') {
        layer = L.geoJSON(f, { style: () => style });
        const label = f.properties.land_use_label || lu;
        const areaText = f.properties.area_m2
          ? ` (${Math.round(f.properties.area_m2).toLocaleString()}㎡)`
          : '';
        layer.bindTooltip(label + areaText, { permanent: false });
      } else if (f.geometry.type === 'LineString' || f.geometry.type === 'MultiLineString') {
        layer = L.geoJSON(f, { style: () => ({ color: style.color, weight: 2, opacity: 0.7 }) });
      }
      if (layer) this._resultLayer.addLayer(layer);
    });
    this.store.setResults(features);
  }

  getInputLayer() { return this._inputLayer; }
  getResultLayer() { return this._resultLayer; }
}
