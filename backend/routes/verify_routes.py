"""Image Integrity Verification Routes."""

from flask import Blueprint, request, jsonify, current_app
from backend.services.hashing import compute_sha256, to_bytes32_hex
from backend.services.blockchain_service import BlockchainService
from backend.utils.validation import validate_image_bytes

verify_bp = Blueprint("verify", __name__, url_prefix="/api/image")


@verify_bp.route("/hash", methods=["POST"])
def compute_hash():
    """Compute exact-file SHA-256 hash of an uploaded file."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    file = request.files["image"]
    file_bytes = file.read()
    validate_image_bytes(file_bytes)

    digest = compute_sha256(file_bytes)
    solidity_hash = to_bytes32_hex(digest)

    return jsonify({
        "success": True,
        "filename": file.filename,
        "file_size": len(file_bytes),
        "sha256_hash": solidity_hash
    })


@verify_bp.route("/verify", methods=["POST"])
def verify_image():
    """Verify image file integrity against the blockchain registry."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    file = request.files["image"]
    record_id_input = request.form.get("record_id", "").strip()

    file_bytes = file.read()
    validate_image_bytes(file_bytes)

    actual_hash_hex = compute_sha256(file_bytes)
    actual_hash = to_bytes32_hex(actual_hash_hex)

    blockchain_svc = BlockchainService(rpc_url=current_app.config.get("BLOCKCHAIN_RPC_URL"))
    status_info = blockchain_svc.get_status()

    if not status_info["online"]:
        return jsonify({
            "success": True,
            "status": "VERIFICATION_UNAVAILABLE",
            "actual_hash": actual_hash,
            "expected_hash": None,
            "blockchain_status": status_info,
            "description": "Blockchain node is offline or unreachable. Unable to verify on-chain integrity."
        })

    # Case 1: Record ID specified by user
    if record_id_input:
        try:
            record = blockchain_svc.get_record(record_id_input)
            if not record:
                return jsonify({
                    "success": True,
                    "status": "NOT_REGISTERED",
                    "actual_hash": actual_hash,
                    "expected_hash": None,
                    "record_id": record_id_input,
                    "blockchain_status": status_info,
                    "description": f"No blockchain record exists with ID '{record_id_input}'."
                })

            expected_hash = record["imageHash"] if "imageHash" in record else record.get("image_hash")
            is_match = (actual_hash.lower() == expected_hash.lower())

            return jsonify({
                "success": True,
                "status": "MATCH" if is_match else "MISMATCH",
                "actual_hash": actual_hash,
                "expected_hash": expected_hash,
                "record": record,
                "blockchain_status": status_info,
                "description": (
                    "Cryptographic MATCH: The image bytes exactly match the on-chain registered fingerprint."
                    if is_match
                    else "Cryptographic MISMATCH: The image file bytes differ from the registered record. File was modified, re-compressed, or substituted."
                )
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": f"Error querying blockchain: {str(e)}"
            }), 500

    # Case 2: Automatic lookup by computed image hash
    record = blockchain_svc.get_record_by_hash(actual_hash)
    if record:
        return jsonify({
            "success": True,
            "status": "MATCH",
            "actual_hash": actual_hash,
            "expected_hash": actual_hash,
            "record": record,
            "blockchain_status": status_info,
            "description": "Cryptographic MATCH: Found active on-chain record matching this exact file hash."
        })
    else:
        return jsonify({
            "success": True,
            "status": "NOT_REGISTERED",
            "actual_hash": actual_hash,
            "expected_hash": None,
            "record": None,
            "blockchain_status": status_info,
            "description": "NOT REGISTERED: This exact image hash was not found in the StegoChain smart contract registry."
        })
