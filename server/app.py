"""
Flask application — Urban Design Layout Tool API
"""
from flask import Flask, request, jsonify
from flask_cors import CORS

from processing.pipeline import run as run_pipeline


def create_app():
    app = Flask(__name__)
    CORS(app)

    @app.get('/health')
    def health():
        return jsonify({'status': 'ok'})

    @app.post('/api/process')
    def process():
        data = request.get_json(force=True, silent=True)
        if not data:
            return jsonify({'error': '유효한 JSON이 아닙니다'}), 400

        if data.get('type') != 'FeatureCollection':
            return jsonify({'error': 'GeoJSON FeatureCollection이어야 합니다'}), 400

        features = data.get('features', [])
        if not features:
            return jsonify({'error': '처리할 피처가 없습니다'}), 400

        # Validate: at least one road feature
        road_count = sum(
            1 for f in features
            if f.get('properties', {}).get('feature_type') == 'road'
        )
        if road_count == 0:
            return jsonify({'error': '도로 피처가 최소 1개 필요합니다'}), 400

        try:
            result = run_pipeline(data)
        except Exception as e:
            app.logger.exception('Pipeline error')
            return jsonify({'error': f'처리 오류: {str(e)}'}), 500

        return jsonify(result)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
