/**
 * Urban Design Layout Tool — main entry point
 * Supports: road centerline drawing, park polygon drawing,
 *           server-side processing, result visualization
 */
import { DrawingManager } from './drawing/DrawingManager.js';
import { FeatureStore }   from './geojson/FeatureStore.js';
import { LAND_USE_STYLES, LAND_USE_LABELS } from './geojson/Schema.js';

// ── Map initialization ──────────────────────────────────────────────────────
const map = L.map('map', {
  center: [37.5665, 126.9780],  // Seoul default
  zoom: 15,
  zoomControl: true,
  attributionControl: false,
});

L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
  attribution: '© OpenStreetMap © CARTO',
  subdomains: 'abcd',
  maxZoom: 20,
}).addTo(map);

// ── Store & Drawing Manager ─────────────────────────────────────────────────
const store = new FeatureStore();
const dm = new DrawingManager(map, store);

// ── UI references ───────────────────────────────────────────────────────────
const statusText   = document.getElementById('status-text');
const featureCount = document.getElementById('feature-count');
const toolBtns     = document.querySelectorAll('.tool-btn[data-tool]');
const overlay      = document.getElementById('processing-overlay');

// ── Feature count updates ───────────────────────────────────────────────────
store.onChange(({ roads, parks, blocks }) => {
  featureCount.textContent = `도로: ${roads}  공원: ${parks}  블록: ${blocks}`;
});

// ── Tool buttons ─────────────────────────────────────────────────────────────
toolBtns.forEach(btn => {
  btn.addEventListener('click', () => {
    toolBtns.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');

    const tool = btn.dataset.tool;
    const roadClass = btn.dataset.roadClass || null;
    dm.setTool(tool, roadClass);

    const labels = {
      road: { arterial: '간선도로 센터라인을 그려주세요 (탭하여 꺾기, 더블탭 완료)',
               collector: '집산도로 센터라인을 그려주세요',
               local: '국지도로 센터라인을 그려주세요' },
      park: '공원 경계를 그려주세요 (탭하여 꼭짓점, 더블탭 완료)',
    };
    statusText.textContent = tool === 'road'
      ? labels.road[roadClass] ?? '도로를 그려주세요'
      : labels[tool];
  });
});

// ── Undo / Clear ─────────────────────────────────────────────────────────────
document.getElementById('btn-undo').addEventListener('click', () => dm.undo());
document.getElementById('btn-clear').addEventListener('click', () => {
  if (confirm('모든 요소를 삭제하시겠습니까?')) {
    dm.clear();
    statusText.textContent = '초기화되었습니다';
  }
});

// ── Process: send to Flask server ───────────────────────────────────────────
document.getElementById('btn-process').addEventListener('click', async () => {
  const fc = store.toFeatureCollection();
  if (fc.features.length === 0) {
    statusText.textContent = '먼저 도로나 공원을 그려주세요';
    return;
  }

  overlay.classList.remove('hidden');
  statusText.textContent = '서버에서 처리 중...';

  try {
    const res = await fetch('/api/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(fc),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: res.statusText }));
      throw new Error(err.error || '서버 오류');
    }

    const result = await res.json();
    const resultFeatures = result.features || [];

    // Attach Korean labels
    resultFeatures.forEach(f => {
      if (f.properties.land_use) {
        f.properties.land_use_label = LAND_USE_LABELS[f.properties.land_use] ?? f.properties.land_use;
      }
    });

    dm.showResults(resultFeatures, LAND_USE_STYLES);

    const blocks = resultFeatures.filter(f => f.properties.feature_type === 'block');
    statusText.textContent = `처리 완료 — 블록 ${blocks.length}개 생성됨`;

    // Auto-fit to results
    if (resultFeatures.length > 0) {
      try {
        const gj = L.geoJSON({ type: 'FeatureCollection', features: resultFeatures });
        map.fitBounds(gj.getBounds().pad(0.1));
      } catch (_) {}
    }
  } catch (e) {
    statusText.textContent = `오류: ${e.message}`;
    console.error(e);
  } finally {
    overlay.classList.add('hidden');
  }
});

// ── Export GeoJSON ───────────────────────────────────────────────────────────
document.getElementById('btn-export').addEventListener('click', () => {
  const inputFC = store.toFeatureCollection();
  const resultFC = { type: 'FeatureCollection', features: store.getResults() };
  const exportData = {
    input: inputFC,
    result: resultFC,
    exported_at: new Date().toISOString(),
  };

  const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `urban_design_${Date.now()}.json`;
  a.click();
  URL.revokeObjectURL(url);
  statusText.textContent = 'GeoJSON 파일이 다운로드되었습니다 (Rhino 가져오기에 사용)';
});

// ── Initial tool ─────────────────────────────────────────────────────────────
dm.setTool('road', 'arterial');
