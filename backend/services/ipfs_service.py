"""Optional Decentralized Storage (IPFS) Integration Service.

Connects to a local IPFS daemon (e.g. Kubo at 127.0.0.1:5001) or provides a transparent
simulated local content-addressable storage adapter for demonstration environments.
Always stores only encrypted stego-images; never stores plaintext messages or keys.
"""

import hashlib
import io
import os
from typing import Optional, Dict
import requests

class IPFSService:
    def __init__(self, api_url: str = "http://127.0.0.1:5001/api/v0", local_storage_dir: Optional[str] = None):
        self.api_url = api_url.rstrip("/")
        if local_storage_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.storage_dir = os.path.join(base_dir, "uploads", "ipfs_store")
        else:
            self.storage_dir = local_storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)

    def is_node_online(self) -> bool:
        """Check if a real local IPFS daemon is responding."""
        try:
            resp = requests.post(f"{self.api_url}/version", timeout=1.0)
            return resp.status_code == 200
        except Exception:
            return False

    def upload_image(self, image_bytes: bytes, filename: str = "stego.png") -> dict:
        """Upload stego-image to IPFS or local content-addressed storage fallback."""
        # Compute standard SHA-256 for integrity reference
        file_hash = hashlib.sha256(image_bytes).hexdigest()

        if self.is_node_online():
            try:
                files = {"file": (filename, io.BytesIO(image_bytes), "image/png")}
                resp = requests.post(f"{self.api_url}/add", files=files, timeout=10.0)
                resp.raise_for_status()
                data = resp.json()
                cid = data.get("Hash")
                return {
                    "cid": cid,
                    "storage_provider": "LOCAL_IPFS_DAEMON",
                    "file_size": len(image_bytes),
                    "sha256_hash": file_hash,
                    "is_simulated": False,
                    "status": "STORED_ON_IPFS"
                }
            except Exception as e:
                pass  # Fall through to local fallback

        # Local fallback content-addressed simulation (CID format: Qm + hex digest)
        simulated_cid = "Qm" + file_hash[:44]
        target_path = os.path.join(self.storage_dir, simulated_cid)
        with open(target_path, "wb") as f:
            f.write(image_bytes)

        return {
            "cid": simulated_cid,
            "storage_provider": "LOCAL_CONTENT_ADDRESSED_FALLBACK",
            "file_size": len(image_bytes),
            "sha256_hash": file_hash,
            "is_simulated": True,
            "status": "STORED_LOCALLY",
            "note": "IPFS daemon offline. Stored in local content-addressed sandbox for demonstration."
        }

    def retrieve_image(self, cid: str) -> Optional[bytes]:
        """Retrieve stored stego-image bytes by CID."""
        # Check local sandbox first
        target_path = os.path.join(self.storage_dir, cid)
        if os.path.exists(target_path):
            with open(target_path, "rb") as f:
                return f.read()

        # If real IPFS node online, attempt cat
        if self.is_node_online():
            try:
                resp = requests.post(f"{self.api_url}/cat", params={"arg": cid}, timeout=10.0)
                if resp.status_code == 200:
                    return resp.content
            except Exception:
                return None

        return None
