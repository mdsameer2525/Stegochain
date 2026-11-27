"""Configuration settings for StegoChain Backend."""

import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "stegochain-dev-secret-key-3.14")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max payload
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    TEMP_FOLDER = os.path.join(BASE_DIR, "temp")
    
    BLOCKCHAIN_RPC_URL = os.environ.get("BLOCKCHAIN_RPC_URL", "http://127.0.0.1:8545")
    DEPLOYMENT_FILE = os.path.join(BASE_DIR, "blockchain_deployment.json")
    
    IPFS_API_URL = os.environ.get("IPFS_API_URL", "http://127.0.0.1:5001/api/v0")
