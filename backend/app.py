"""StegoChain Flask Application Entry Point."""

import os
import sys
from pathlib import Path

# Add project root to sys.path so backend package can be imported from any working directory
project_root = str(Path(__file__).resolve().parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS

from backend.config import Config
from backend.utils.errors import StegoChainError
from backend.routes.stego_routes import stego_bp
from backend.routes.verify_routes import verify_bp
from backend.routes.blockchain_routes import blockchain_bp
from backend.routes.storage_routes import storage_bp
from backend.routes.network_monitor_routes import network_bp, record_server_request


def create_app(config_class=Config):
    """Application factory for StegoChain backend."""
    frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
    app = Flask(__name__, static_folder=frontend_dir, static_url_path="")
    app.config.from_object(config_class)

    # Enable CORS for local development
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Ensure required folders exist
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["TEMP_FOLDER"], exist_ok=True)

    # Register Blueprints
    app.register_blueprint(stego_bp)
    app.register_blueprint(verify_bp)
    app.register_blueprint(blockchain_bp)
    app.register_blueprint(storage_bp)
    app.register_blueprint(network_bp)

    # Observe remote clients that actually contact the Flask application.
    # The network inventory API itself is excluded inside record_server_request.
    @app.before_request
    def observe_flask_client():
        record_server_request(
            request.remote_addr or "",
            request.method,
            request.path,
            request.headers.get("User-Agent", ""),
        )

    # Health check endpoint
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "HEALTHY",
            "service": "StegoChain API",
            "version": "1.0.0"
        })

    # Serve Frontend UI
    @app.route("/")
    def serve_frontend_index():
        return send_from_directory(frontend_dir, "index.html")

    @app.route("/<path:path>")
    def serve_frontend_assets(path):
        if os.path.exists(os.path.join(frontend_dir, path)):
            return send_from_directory(frontend_dir, path)
        return send_from_directory(frontend_dir, "index.html")

    # Global Error Handlers
    @app.errorhandler(StegoChainError)
    def handle_stegochain_error(err):
        return jsonify({
            "success": False,
            "error": err.message,
            "error_type": err.__class__.__name__
        }), err.status_code

    @app.errorhandler(413)
    def handle_large_file(err):
        return jsonify({
            "success": False,
            "error": "File size exceeds the 16 MB maximum upload limit."
        }), 413

    @app.errorhandler(404)
    def handle_not_found(err):
        return jsonify({
            "success": False,
            "error": "The requested API endpoint was not found."
        }), 404

    @app.errorhandler(500)
    def handle_server_error(err):
        return jsonify({
            "success": False,
            "error": "An internal server error occurred. Check server logs."
        }), 500

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("PORT", 5000))
    print(f"[*] Starting StegoChain Server on http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
