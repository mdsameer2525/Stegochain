# StegoChain 🛡️🔗

> **Hide the Message. Verify the Image. Trust the Proof.**  
> *A Blockchain-Based Secure Hidden-Message Image Transmission and Verification Platform.*

[![Python](https://img.shields.io/badge/Python-3.14-blue.svg)](https://python.org)
[![Solidity](https://img.shields.io/badge/Solidity-^0.8.20-363636.svg)](https://soliditylang.org)
[![Hardhat](https://img.shields.io/badge/Hardhat-2.22-yellow.svg)](https://hardhat.org)
[![Flask](https://img.shields.io/badge/Flask-3.1-black.svg)](https://palletsprojects.com/p/flask/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-43%20Passed-brightgreen.svg)]()

---

## 1. Project Overview

**StegoChain** is a full-stack, security-conscious academic engineering project that unifies three distinct defense layers:
1. **Image Steganography**: Conceals the *existence* of confidential data inside lossless PNG images using 1-bit Least Significant Bit (LSB) substitution across RGB channels while preserving alpha transparency.
2. **Authenticated Encryption**: Protects message *contents* with AES-256-GCM. Derives cryptographic keys using `scrypt` key derivation function (KDF) with 128-bit random salts and 96-bit unique nonces.
3. **Blockchain-Based Integrity**: Registers the exact-byte SHA-256 fingerprint of the finalized stego-image in an immutable **Ethereum Solidity smart contract** (`StegoChainRegistry`). Enables recipients to independently verify that the image has not been tampered with or recompressed without ever exposing confidential messages or keys on-chain.

---

## 2. System Architecture

```
                       [ SENDER ]
                           │
       ┌───────────────────┴───────────────────┐
       ▼                                       ▼
  Secret Message                         Cover Image (PNG)
       │                                       │
  [ scrypt KDF + AES-256-GCM ]                 │
       │                                       ▼
  Encrypted Payload (STEG01 Header) ──► [ LSB Embedding Engine ]
                                               │
                                               ▼
                                      Final Stego-Image (PNG)
                                               │
                          ┌────────────────────┴────────────────────┐
                          ▼                                         ▼
                 Exact-File SHA-256 Digest                     Download PNG
                          │                                         │
                          ▼                                         ▼
           [ StegoChainRegistry Contract ]                    [ RECIPIENT ]
            (recordId, hash, sender, time)                          │
                          ▲                                         ▼
                          │                               Verify Hash on Chain
                          │                                         │
                          │                                [ MATCH / MISMATCH ]
                          │                                         │
                          └───────────────────────────────── Extract & Decrypt
                                                          (Authenticated AES-GCM)
```

---

## 3. Technology Stack

- **Frontend**: Vanilla HTML5, CSS3 (Modern Cybersecurity Dark Theme), Modular JavaScript (`app.js`, `api.js`, `stego-ui.js`, `blockchain-ui.js`), Responsive Design.
- **Backend**: Python 3.14, Flask 3.1, Pillow 12.2 (Lossless Image Processing), NumPy 2.5 (Matrix & Distortion Analysis), Python `cryptography` 49.0 (AES-256-GCM, scrypt KDF).
- **Blockchain**: Solidity 0.8.20 (`StegoChainRegistry`), Hardhat 2.22, ethers.js 6.11, Local Hardhat Network (Chain ID 31337).
- **Testing**: Pytest (36 automated tests), Mocha/Chai (7 smart contract tests).
- **Optional Storage**: IPFS (Local Kubo daemon adapter with sandboxed content-addressed fallback).

---

## 4. Quick Start & Demonstration

### Prerequisites
- Python 3.10+ (Tested on Python 3.14)
- Node.js v18+ & npm (Tested on Node.js v20)
- Windows PowerShell / Linux Bash

### Installation

```bash
# Clone or navigate to the project directory
cd stegochain

# Install Node.js dependencies (Hardhat & Ethers)
npm install

# Install Python backend dependencies
python -m pip install -r requirements.txt
```

### Running the Application

#### Option A: Universal Python Launcher (Recommended - Works on any terminal)
```bash
python run_demo.py
```
*Automatically boots the local Hardhat node, deploys the smart contract, launches the Flask server, and opens your browser.*

#### Option B: Windows Batch Script
Double-click or run:
```cmd
start_local_demo.bat
```

#### Option C: PowerShell Launcher (if ExecutionPolicy is enabled)
If your PowerShell execution policy allows scripts:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_local_demo.ps1
```

#### Option B: Manual Multi-Terminal Startup

**Terminal 1 — Local Blockchain Node:**
```bash
npx hardhat node
```

**Terminal 2 — Deploy Smart Contract:**
```bash
npm run deploy:local
```

**Terminal 3 — Start Flask Backend & Web Dashboard:**
```bash
python backend/app.py
```
Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your web browser.

---

## 5. Automated Test Suite

StegoChain includes 43 comprehensive automated tests with a 100% pass rate:

```bash
# Run all Python Unit and API tests (36 tests)
python -m pytest tests/ -v

# Run Solidity Smart Contract tests (7 tests)
npx hardhat test
```

### Test Coverage Highlights:
- **Steganography**: Empty messages, multilingual Unicode/emojis, binary payloads, max capacity, 1-byte overflow rejection, RGBA alpha channel preservation, corrupted header detection.
- **Cryptography**: AES-256-GCM authenticated encryption roundtrip, random salt/nonce uniqueness, wrong passphrase failure, 1-bit ciphertext tampering detection.
- **Integrity**: SHA-256 avalanche effect, bytes32 conversion, match/mismatch verification.
- **Image Quality**: MSE calculation, infinite PSNR handling for identical images, SSIM structural similarity.
- **Smart Contract**: Fingerprint registration, event emission, duplicate rejection, zero-value checks, reverse lookup by hash, array indexing.
- **REST API**: Health check, capacity calculation, upload handling, path traversal security.

---

## 6. REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check endpoint returning service status. |
| `POST` | `/api/stego/capacity` | Analyzes image dimensions and returns usable payload byte capacity. |
| `POST` | `/api/stego/embed` | Encrypts payload (AES-256-GCM), embeds via LSB, calculates PSNR/SSIM, hashes output PNG. |
| `POST` | `/api/stego/extract` | Extracts LSB payload, validates authenticated tag, decrypts plaintext message. |
| `GET` | `/api/stego/download/<file_id>` | Serves finalized stego PNG file for download. |
| `POST` | `/api/image/hash` | Computes exact-file SHA-256 hash. |
| `POST` | `/api/image/verify` | Compares uploaded image hash against on-chain smart contract record. |
| `GET` | `/api/blockchain/status` | Returns blockchain node connection state, chain ID, block height, and contract address. |
| `POST` | `/api/blockchain/register` | Submits real on-chain transaction registering `(recordId, imageHash)`. |
| `GET` | `/api/blockchain/records` | Enumerates all on-chain registered records for the Blockchain Explorer. |
| `GET` | `/api/blockchain/record/<id>` | Queries smart contract for a specific record. |
| `POST` | `/api/storage/upload` | Uploads stego-image to IPFS or content-addressed storage fallback. |

---

## 7. Security Disclosures & Threat Boundaries

- **Steganography vs. Encryption vs. Blockchain**: Steganography hides message *existence*; encryption protects *confidentiality*; blockchain ensures *tamper-evident proof of existence*.
- **Integrity vs. Authenticity**: A blockchain `MATCH` proves the file bytes are identical to the registered record. It does *not* prove real-world truthfulness of the image or sender identity.
- **Compression Sensitivity**: LSB steganography requires lossless formats (PNG). Converting to JPEG or resizing will destroy LSB bits and invalidate the SHA-256 digest.
- **Zero On-Chain Plaintext**: The smart contract stores only `(recordId, imageHash, sender, timestamp)`. It never stores plaintexts, passwords, encryption keys, or images.

---

## 8. License

Distributed under the MIT License. Developed for academic research, education, and cybersecurity project evaluation.

---

## 9. Cyber Network Monitor (new)

The **Network Monitor** tab adds a local-only dashboard with an animated globe/topology view, radar panel, live activity log, device inventory, and trusted-device registration.

### What it actually discovers

- **Windows Wi-Fi/LAN:** reads the operating system's IPv4 neighbour cache (`Get-NetNeighbor`, with `arp -a` as a fallback). This is passive discovery; it does not sweep IP ranges and may not show every device connected to the router or hotspot.
- **Bluetooth LE:** when the optional `bleak` dependency is installed and Windows Bluetooth permissions/adapter support it, the Scan button performs a short advertisement scan. A detected advertisement does not prove that the device is paired or connected.
- **Registration:** Register marks a discovered identifier as trusted in `backend/network_registry.json` on this computer. Unknown/unregistered is a local app classification, not a maliciousness verdict.
- **Distance:** LAN/Wi-Fi distance is not available from neighbour-cache records. Bluetooth distance is a rough RSSI-based estimate and can be inaccurate indoors; it is not precise ranging.
- **Privacy:** `/api/network/*` endpoints reject non-local requests. Keep the Flask server on a trusted machine and do not expose it publicly.

### Run it

Install Python requirements (the Bluetooth package is optional and Windows-only):

```powershell
python -m pip install -r requirements.txt
```

Start StegoChain using your usual launcher. Open `http://127.0.0.1:5000`, select **Network Monitor**, then choose **Scan Network + Bluetooth**. If Bluetooth is not available, Wi-Fi/LAN observations still work and the dashboard explains the limitation.

The monitor is an add-on; the existing steganography, encryption, verification, and blockchain screens remain in place.
