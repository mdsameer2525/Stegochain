"""Decentralized Storage (IPFS) Routes."""

from flask import Blueprint, request, jsonify, send_file, current_app
import io

from backend.services.ipfs_service import IPFSService

storage_bp = Blueprint("storage", __name__, url_prefix="/api/storage")


@storage_bp.route("/status", methods=["GET"])
def get_storage_status():
    """Check IPFS node connection status."""
    svc = IPFSService(api_url=current_app.config.get("IPFS_API_URL"))
    online = svc.is_node_online()
    return jsonify({
        "success": True,
        "ipfs_online": online,
        "mode": "IPFS_DAEMON" if online else "LOCAL_FALLBACK"
    })


@storage_bp.route("/upload", methods=["POST"])
def upload_file():
    """Upload encrypted stego-image to IPFS or content-addressed storage fallback."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    file = request.files["image"]
    image_bytes = file.read()

    svc = IPFSService(api_url=current_app.config.get("IPFS_API_URL"))
    result = svc.upload_image(image_bytes, filename=file.filename or "stego.png")

    return jsonify({
        "success": True,
        "storage": result
    })


@storage_bp.route("/retrieve/<cid>", methods=["GET"])
def retrieve_file(cid):
    """Retrieve stego-image by Content Identifier (CID)."""
    svc = IPFSService(api_url=current_app.config.get("IPFS_API_URL"))
    image_bytes = svc.retrieve_image(cid)

    if not image_bytes:
        return jsonify({"error": f"Content ID '{cid}' not found or unreachable."}), 404

    return send_file(
        io.BytesIO(image_bytes),
        mimetype="image/png",
        as_attachment=True,
        download_name=f"stego_{cid[:8]}.png"
    )
