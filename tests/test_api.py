"""Automated API Integration Tests for StegoChain Flask Endpoints."""

import io
import pytest
from PIL import Image

from backend.app import create_app


def create_test_png(width=50, height=50, color=(100, 150, 200)) -> bytes:
    """Helper to generate in-memory PNG bytes."""
    img = Image.new("RGB", (width, height), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


class TestStegoChainAPI:

    def test_health_check(self, client):
        """GET /api/health returns 200 OK."""
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.get_json()
        assert data["status"] == "HEALTHY"

    def test_capacity_endpoint(self, client):
        """POST /api/stego/capacity returns image dimensions and capacity."""
        png_bytes = create_test_png(40, 40)
        data = {
            "image": (io.BytesIO(png_bytes), "test.png")
        }
        res = client.post("/api/stego/capacity", data=data, content_type="multipart/form-data")
        assert res.status_code == 200
        json_data = res.get_json()
        assert json_data["success"] is True
        assert json_data["capacity"]["width"] == 40
        assert json_data["capacity"]["height"] == 40
        assert json_data["capacity"]["max_payload_bytes"] > 0

    def test_embed_and_extract_flow(self, client):
        """Test full HTTP workflow: embed message -> extract message -> verify matches."""
        png_bytes = create_test_png(60, 60)
        secret_msg = "TopSecretStegoChainAPI_2026! 🚀"
        passphrase = "SecretPassphrase#42"

        # 1. Embed
        embed_data = {
            "cover_image": (io.BytesIO(png_bytes), "cover.png"),
            "message": secret_msg,
            "passphrase": passphrase,
            "title": "API Test Image"
        }
        res_embed = client.post("/api/stego/embed", data=embed_data, content_type="multipart/form-data")
        assert res_embed.status_code == 200
        embed_json = res_embed.get_json()

        assert embed_json["success"] is True
        assert "file_id" in embed_json
        assert "sha256_hash" in embed_json
        assert embed_json["sha256_hash"].startswith("0x")
        assert "metrics" in embed_json
        assert embed_json["metrics"]["psnr"] > 40.0

        # Download generated stego image
        file_id = embed_json["file_id"]
        res_dl = client.get(f"/api/stego/download/{file_id}")
        assert res_dl.status_code == 200
        stego_bytes = res_dl.data
        assert len(stego_bytes) > 0

        # 2. Extract with correct passphrase
        extract_data = {
            "stego_image": (io.BytesIO(stego_bytes), "stego.png"),
            "passphrase": passphrase
        }
        res_extract = client.post("/api/stego/extract", data=extract_data, content_type="multipart/form-data")
        assert res_extract.status_code == 200
        extract_json = res_extract.get_json()
        assert extract_json["success"] is True
        assert extract_json["message"] == secret_msg

        # 3. Extract with incorrect passphrase
        extract_wrong = {
            "stego_image": (io.BytesIO(stego_bytes), "stego.png"),
            "passphrase": "WrongPassword!"
        }
        res_wrong = client.post("/api/stego/extract", data=extract_wrong, content_type="multipart/form-data")
        assert res_wrong.status_code == 400
        wrong_json = res_wrong.get_json()
        assert wrong_json["success"] is False
        assert "Decryption failed" in wrong_json["error"]

    def test_image_hash_endpoint(self, client):
        """POST /api/image/hash computes exact SHA-256."""
        png_bytes = create_test_png(20, 20)
        data = {
            "image": (io.BytesIO(png_bytes), "sample.png")
        }
        res = client.post("/api/image/hash", data=data, content_type="multipart/form-data")
        assert res.status_code == 200
        json_data = res.get_json()
        assert json_data["success"] is True
        assert json_data["sha256_hash"].startswith("0x")
        assert len(json_data["sha256_hash"]) == 66

    def test_blockchain_status_endpoint(self, client):
        """GET /api/blockchain/status returns honest connectivity info."""
        res = client.get("/api/blockchain/status")
        assert res.status_code == 200
        json_data = res.get_json()
        assert json_data["success"] is True
        assert "status" in json_data
        assert "online" in json_data["status"]

    def test_storage_upload_and_retrieve(self, client):
        """Test optional content-addressed storage upload and retrieval."""
        png_bytes = create_test_png(20, 20)
        data = {
            "image": (io.BytesIO(png_bytes), "store.png")
        }
        res_up = client.post("/api/storage/upload", data=data, content_type="multipart/form-data")
        assert res_up.status_code == 200
        up_json = res_up.get_json()
        assert up_json["success"] is True
        cid = up_json["storage"]["cid"]

        res_get = client.get(f"/api/storage/retrieve/{cid}")
        assert res_get.status_code == 200
        assert res_get.data == png_bytes
