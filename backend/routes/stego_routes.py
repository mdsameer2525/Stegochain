"""Steganography REST API Routes."""

import base64
import os
import uuid
from flask import Blueprint, request, jsonify, send_file, current_app
from PIL import Image

from backend.services.steganography import embed_payload, extract_payload, get_image_capacity
from backend.services.encryption import encrypt_payload, decrypt_payload_as_text
from backend.services.hashing import compute_sha256, to_bytes32_hex
from backend.services.image_quality import calculate_metrics
from backend.services.steganalysis import analyze_steganography
from backend.services.blockchain_service import BlockchainService
from backend.utils.validation import validate_image_bytes, sanitize_filename
from backend.utils.errors import StegoChainError

stego_bp = Blueprint("stego", __name__, url_prefix="/api/stego")

# In-memory and file cache for generated stego images
GENERATED_IMAGES = {}


@stego_bp.route("/capacity", methods=["POST"])
def get_capacity():
    """Analyze image and return usable payload capacity."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400
    
    file = request.files["image"]
    file_bytes = file.read()
    img = validate_image_bytes(file_bytes)
    
    cap = get_image_capacity(img)
    return jsonify({
        "success": True,
        "filename": sanitize_filename(file.filename),
        "capacity": cap
    })


@stego_bp.route("/embed", methods=["POST"])
def embed_message():
    """Encrypt message, embed via LSB steganography, hash output, and compute metrics."""
    if "cover_image" not in request.files:
        return jsonify({"error": "Cover image file is required."}), 400
    
    cover_file = request.files["cover_image"]
    message = request.form.get("message", "")
    passphrase = request.form.get("passphrase", "")
    title = request.form.get("title", "Untitled Stego-Record")

    if not message:
        return jsonify({"error": "Secret message cannot be empty."}), 400
    if not passphrase:
        return jsonify({"error": "Encryption passphrase is required."}), 400

    cover_bytes = cover_file.read()
    cover_img = validate_image_bytes(cover_bytes)

    # 1. Encrypt message with authenticated AES-256-GCM + scrypt
    encrypted_payload = encrypt_payload(message, passphrase)

    # 2. Embed encrypted payload into cover image using LSB engine
    stego_img, stego_png_bytes, embed_stats = embed_payload(cover_img, encrypted_payload)

    # 3. Compute exact-file SHA-256 hash over the finalized PNG bytes
    file_sha256 = compute_sha256(stego_png_bytes)
    solidity_hash = to_bytes32_hex(file_sha256)

    # 4. Generate random 32-byte record ID
    record_id = "0x" + uuid.uuid4().hex + uuid.uuid4().hex

    # 5. Calculate image distortion metrics
    quality_metrics = calculate_metrics(cover_img, stego_img)

    # 6. Run baseline steganalysis
    steganalysis_result = analyze_steganography(stego_img)

    # 7. Store in cache / temp folder for download
    file_id = uuid.uuid4().hex
    temp_dir = current_app.config.get("TEMP_FOLDER")
    if temp_dir:
        os.makedirs(temp_dir, exist_ok=True)
        file_path = os.path.join(temp_dir, f"{file_id}.png")
        with open(file_path, "wb") as f:
            f.write(stego_png_bytes)
    GENERATED_IMAGES[file_id] = stego_png_bytes

    # Convert to base64 data URI for direct frontend preview
    b64_png = "data:image/png;base64," + base64.b64encode(stego_png_bytes).decode("ascii")

    return jsonify({
        "success": True,
        "file_id": file_id,
        "title": title,
        "record_id": record_id,
        "sha256_hash": solidity_hash,
        "stego_image_data_uri": b64_png,
        "download_url": f"/api/stego/download/{file_id}",
        "stats": embed_stats,
        "metrics": quality_metrics,
        "steganalysis": steganalysis_result
    })


@stego_bp.route("/extract", methods=["POST"])
def extract_message():
    """Extract stego payload, verify decryption authentication, and check blockchain status."""
    if "stego_image" not in request.files:
        return jsonify({"error": "Stego-image file is required."}), 400

    stego_file = request.files["stego_image"]
    passphrase = request.form.get("passphrase", "")

    if not passphrase:
        return jsonify({"error": "Decryption passphrase is required."}), 400

    stego_bytes = stego_file.read()
    stego_img = validate_image_bytes(stego_bytes)

    # 1. Compute exact-file SHA-256 hash
    file_sha256 = compute_sha256(stego_bytes)
    solidity_hash = to_bytes32_hex(file_sha256)

    # 2. Extract payload using LSB engine
    extracted_payload_bytes = extract_payload(stego_img)

    # 3. Authenticated decryption
    decrypted_text = decrypt_payload_as_text(extracted_payload_bytes, passphrase)

    # 4. Check if registered on blockchain
    blockchain_svc = BlockchainService(rpc_url=current_app.config.get("BLOCKCHAIN_RPC_URL"))
    chain_record = blockchain_svc.get_record_by_hash(solidity_hash)

    return jsonify({
        "success": True,
        "message": decrypted_text,
        "image_hash": solidity_hash,
        "file_size": len(stego_bytes),
        "blockchain_record": chain_record,
        "is_registered": chain_record is not None
    })


@stego_bp.route("/download/<file_id>", methods=["GET"])
def download_stego(file_id):
    """Download the finalized stego PNG file."""
    # Check in-memory cache first
    data = GENERATED_IMAGES.get(file_id)
    if not data:
        temp_dir = current_app.config.get("TEMP_FOLDER")
        if temp_dir:
            file_path = os.path.join(temp_dir, f"{file_id}.png")
            if os.path.exists(file_path):
                return send_file(file_path, mimetype="image/png", as_attachment=True, download_name=f"stego_{file_id[:8]}.png")
        return jsonify({"error": "File not found or expired."}), 404

    import io
    return send_file(
        io.BytesIO(data),
        mimetype="image/png",
        as_attachment=True,
        download_name=f"stego_{file_id[:8]}.png"
    )
