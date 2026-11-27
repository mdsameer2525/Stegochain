"""Blockchain Explorer and Registration Routes."""

from flask import Blueprint, request, jsonify, current_app
from backend.services.blockchain_service import BlockchainService
from backend.services.hashing import to_bytes32_hex

blockchain_bp = Blueprint("blockchain", __name__, url_prefix="/api/blockchain")


@blockchain_bp.route("/status", methods=["GET"])
def get_status():
    """Retrieve current blockchain provider and smart contract status."""
    svc = BlockchainService(rpc_url=current_app.config.get("BLOCKCHAIN_RPC_URL"))
    status = svc.get_status()
    return jsonify({
        "success": True,
        "status": status
    })


@blockchain_bp.route("/register", methods=["POST"])
def register_record():
    """Submit a real on-chain image registration transaction to StegoChainRegistry."""
    data = request.get_json() or {}
    record_id = data.get("record_id")
    image_hash = data.get("image_hash")

    if not record_id:
        return jsonify({"error": "record_id is required."}), 400
    if not image_hash:
        return jsonify({"error": "image_hash is required."}), 400

    svc = BlockchainService(rpc_url=current_app.config.get("BLOCKCHAIN_RPC_URL"))
    
    try:
        receipt = svc.register_image(record_id, image_hash)
        return jsonify({
            "success": True,
            "receipt": receipt
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 502


@blockchain_bp.route("/record/<record_id>", methods=["GET"])
def get_record(record_id):
    """Retrieve record details from smart contract by record ID."""
    svc = BlockchainService(rpc_url=current_app.config.get("BLOCKCHAIN_RPC_URL"))
    try:
        record = svc.get_record(record_id)
        if not record:
            return jsonify({"error": f"Record '{record_id}' not found."}), 404
        return jsonify({
            "success": True,
            "record": record
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blockchain_bp.route("/records", methods=["GET"])
def list_records():
    """Enumerate all on-chain registered records for the Blockchain Explorer."""
    svc = BlockchainService(rpc_url=current_app.config.get("BLOCKCHAIN_RPC_URL"))
    try:
        records = svc.get_all_records()
        return jsonify({
            "success": True,
            "count": len(records),
            "records": records
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
