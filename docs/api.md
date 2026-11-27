# StegoChain REST API Reference

All requests and responses use JSON encoding, except image uploads which utilize `multipart/form-data` and image downloads which return `image/png`.

Base URL: `http://127.0.0.1:5000`

---

## 1. Health Endpoint

### `GET /api/health`
Checks backend service availability.

**Response (200 OK):**
```json
{
  "service": "StegoChain API",
  "status": "HEALTHY",
  "version": "1.0.0"
}
```

---

## 2. Steganography Endpoints

### `POST /api/stego/capacity`
Inspects cover image dimensions and calculates available payload capacity.

**Request:** `multipart/form-data`
- `image`: PNG image file.

**Response (200 OK):**
```json
{
  "capacity": {
    "header_bytes": 10,
    "height": 300,
    "max_payload_bytes": 44990,
    "total_pixels": 120000,
    "total_usable_bytes": 45000,
    "usable_channels": 3,
    "width": 400
  },
  "filename": "sample.png",
  "success": true
}
```

---

### `POST /api/stego/embed`
Encrypts confidential message via AES-256-GCM, embeds into cover image LSBs, computes quality metrics, and hashes finalized output PNG.

**Request:** `multipart/form-data`
- `cover_image`: Cover PNG file (required).
- `message`: Secret text message (required).
- `passphrase`: User secret passphrase (required).
- `title`: Label/title for record (optional).

**Response (200 OK):**
```json
{
  "download_url": "/api/stego/download/32f8b5a0349f4c3d80d3...",
  "file_id": "32f8b5a0349f4c3d80d3...",
  "metrics": {
    "disclaimer": "Image similarity metrics measure visual distortion...",
    "mse": 0.0084,
    "psnr": 68.89,
    "psnr_display": "68.89 dB",
    "quality_rating": "Excellent (Imperceptible distortion)",
    "ssim": 0.9998
  },
  "record_id": "0x5d41402abc4b2a76b9719d911017c592...",
  "sha256_hash": "0x4b227777d4dd1fc61c6f884f48641d02b4d7...",
  "stats": {
    "capacity_utilization_pct": 0.22,
    "header_bytes": 10,
    "height": 300,
    "max_payload_bytes": 44990,
    "mode": "RGB",
    "output_png_size_bytes": 62412,
    "payload_bytes": 98,
    "total_embedded_bytes": 108,
    "width": 400
  },
  "steganalysis": {
    "confidence_percentage": 5.2,
    "estimated_probability": 0.052,
    "verdict": "NATURAL_DISTRIBUTION"
  },
  "stego_image_data_uri": "data:image/png;base64,iVBORw0KGgo...",
  "success": true,
  "title": "Field Report Alpha"
}
```

---

### `POST /api/stego/extract`
Extracts LSB payload from uploaded stego-image, authenticates GCM tag, decrypts message, and checks if image hash is registered on-chain.

**Request:** `multipart/form-data`
- `stego_image`: Stego PNG file (required).
- `passphrase`: Decryption passphrase (required).

**Response (200 OK):**
```json
{
  "blockchain_record": {
    "exists": true,
    "image_hash": "0x4b227777d4dd1fc6...",
    "record_id": "0x5d41402abc4b...",
    "sender": "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
    "timestamp": 1729263456
  },
  "file_size": 62412,
  "image_hash": "0x4b227777d4dd1fc6...",
  "is_registered": true,
  "message": "Top Secret Operational Coordinates: 45.123, -93.456",
  "success": true
}
```

---

### `GET /api/stego/download/<file_id>`
Downloads finalized PNG image.

**Response (200 OK):**
Binary PNG stream with headers:
- `Content-Type: image/png`
- `Content-Disposition: attachment; filename="stego_...png"`

---

## 3. Image Integrity & Verification Endpoints

### `POST /api/image/hash`
Computes exact-file SHA-256 digest of an uploaded file.

**Request:** `multipart/form-data`
- `image`: Image file.

**Response (200 OK):**
```json
{
  "file_size": 62412,
  "filename": "sample.png",
  "sha256_hash": "0x4b227777d4dd1fc6...",
  "success": true
}
```

---

### `POST /api/image/verify`
Compares uploaded image file hash against blockchain records.

**Request:** `multipart/form-data`
- `image`: Image file (required).
- `record_id`: Blockchain record ID (optional).

**Response (200 OK - Match):**
```json
{
  "actual_hash": "0x4b227777d4dd1fc6...",
  "blockchain_status": {
    "block_number": 5,
    "chain_id": 31337,
    "contract_address": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
    "network_mode": "HARDHAT_LOCAL",
    "online": true
  },
  "description": "Cryptographic MATCH: Found active on-chain record matching this exact file hash.",
  "expected_hash": "0x4b227777d4dd1fc6...",
  "record": {
    "image_hash": "0x4b227777d4dd1fc6...",
    "record_id": "0x5d41402abc4b...",
    "sender": "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
    "timestamp": 1729263456
  },
  "status": "MATCH",
  "success": true
}
```

---

## 4. Blockchain Endpoints

### `GET /api/blockchain/status`
Returns live blockchain RPC connection status and contract deployment address.

### `POST /api/blockchain/register`
Registers `(record_id, image_hash)` on the `StegoChainRegistry` contract.

**Request Body (JSON):**
```json
{
  "record_id": "0x5d41402abc4b2a76b9719d911017c592...",
  "image_hash": "0x4b227777d4dd1fc61c6f884f48641d02b4d7..."
}
```

**Response (200 OK):**
```json
{
  "receipt": {
    "block_number": 6,
    "contract_address": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
    "gas_used": 68420,
    "image_hash": "0x4b227777...",
    "record_id": "0x5d41402a...",
    "sender": "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
    "status": "CONFIRMED",
    "transaction_hash": "0x9c3132e650b07a5f..."
  },
  "success": true
}
```

### `GET /api/blockchain/records`
Lists all on-chain registered records for the Blockchain Explorer.
