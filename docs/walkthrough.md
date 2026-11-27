# StegoChain Project Walkthrough & Verification Report

## Project Summary
- **Product Name**: StegoChain
- **Tagline**: Hide the Message. Verify the Image. Trust the Proof.
- **Project Directory**: `C:\Users\samee\.gemini\antigravity\scratch\stegochain`
- **Architecture**: Three-tiered secure image steganography, authenticated encryption, and Ethereum smart contract integrity verification platform.

---

## 1. What Was Implemented

### A. Core Cryptography & Steganography Engine (`backend/services/`)
1. **`steganography.py`**:
   - 1-bit Least Significant Bit (LSB) embedding across RGB channels of lossless PNG images.
   - Preserves RGBA alpha channels untouched, preventing visual transparency artifacts.
   - Versioned header encoding: 6-byte magic marker (`STEG01`) + 4-byte big-endian uint32 payload length.
   - Capacity calculation: $(width \times height \times 3) // 8 - 10$ bytes.
   - Strict boundary checks rejecting oversized payloads before modifying pixel data.
2. **`encryption.py`**:
   - Authenticated AES-256-GCM with `scrypt` key derivation ($N=16384, r=8, p=1$).
   - Fresh 16-byte random salt and 12-byte fresh random nonce per operation.
   - Binary serialization format: `[0x01 (1B)][Salt (16B)][Nonce (12B)][Ciphertext + 16B GCM Tag]`.
   - Constant-time verification & authenticated decryption (raising `DecryptionError` on wrong key or tampered ciphertext).
3. **`hashing.py`**:
   - Exact-file SHA-256 digest computation strictly over finalized PNG output bytes.
   - Conversion to 0x-prefixed 32-byte hex for Solidity `bytes32` compatibility.
   - Avalanche-sensitive integrity verification (`MATCH` vs. `MISMATCH`).
4. **`image_quality.py`**:
   - Computes Mean Squared Error (MSE), Peak Signal-to-Noise Ratio (PSNR in dB), and Structural Similarity Index (SSIM).
   - Handles identical images gracefully ($MSE = 0 \implies PSNR = \infty$).
5. **`steganalysis.py`**:
   - Baseline statistical Chi-Square ($\chi^2$) Pairs of Values (PoVs) test for LSB embedding detection.
6. **`blockchain_service.py`**:
   - Native Ethereum JSON-RPC client communicating with Hardhat node on `127.0.0.1:8545`.
   - Dynamic discovery of contract deployment address and ABI.
   - Handles on-chain transaction submission (`registerImage`) and view queries (`getRecord`, `getRecordByHash`, `getRecordCount`).
7. **`ipfs_service.py`**:
   - Modular decentralized storage client with local content-addressed fallback.

---

### B. Smart Contract & Hardhat Tooling (`contracts/`, `scripts/`, `hardhat.config.js`)
1. **`StegoChainRegistry.sol`**:
   - Immutable on-chain registry for image fingerprints.
   - Enforces unique `recordId`, non-zero hashes, access control, and emits `ImageRegistered` events.
   - Read-only getters for individual records, reverse lookups by hash, and indexed enumeration.
2. **`scripts/deploy.js`**:
   - Deploys `StegoChainRegistry` and generates synchronized deployment metadata for both backend and frontend.
3. **`scripts/start_local_demo.ps1`**:
   - One-click launcher for Windows PowerShell that initializes the node, deploys the contract, and launches the Flask dashboard.

---

### C. Modern Cybersecurity Dashboard Frontend (`frontend/`)
- Dark cybersecurity aesthetic (`#0B0F19`, `#111827`, cyan `#06B6D4`, violet `#8B5CF6`, emerald `#10B981`).
- Seven integrated views:
  1. **Overview / Landing Page**: Core pillars, interactive sender-to-recipient workflow, technology stack, threat model boundaries.
  2. **Security Dashboard**: Live registered fingerprints counter, verification statistics, network height, contract address, recent activity feed.
  3. **Hide Message**: Drag-and-drop cover upload, "Generate Sample Cover" canvas helper, live capacity gauge, passphrase strength meter, embed action, quality metrics table (PSNR, MSE, SSIM, Steganalysis), download PNG button, one-click blockchain registration.
  4. **Extract Message**: Stego PNG upload, passphrase input, authenticated decryption, copyable plaintext, on-chain verification badge.
  5. **Verify Image**: File upload, instant client/server SHA-256 calculation, optional record ID lookup, clear verdict badges (`MATCH`, `MISMATCH`, `NOT_REGISTERED`, `OFFLINE`).
  6. **Blockchain Explorer**: Searchable read-only public ledger of all on-chain registered records.
  7. **Settings & Docs**: Runtime configuration table, local blockchain quickstart, security disclosures.

---

### D. Comprehensive Academic Documentation (`docs/`, `README.md`)
1. **`README.md`**: Complete project overview, architecture diagram, installation, startup options, API table, testing commands, security disclosures.
2. **`docs/architecture.md`**: Technical component specifications, mathematical formulas, data models, sequence diagrams.
3. **`docs/threat_model.md`**: Formal STRIDE threat analysis, asset boundaries, attack vectors, mitigations, and residual risks.
4. **`docs/api.md`**: REST API documentation with sample request/response payloads.
5. **`docs/testing.md`**: Automated test suite report detailing coverage and execution results.
6. **`docs/project_report.md`**: Full academic college project report (Abstract, Introduction, Problem Definition, Methodology, Algorithms, Experimental Results, Gas Benchmarks, Security Evaluation, References).

---

## 2. Validation & Test Results

### Automated Test Suite: 43 / 43 Passed (100%)

| Test Suite | File | Tests | Result | Time |
| :--- | :--- | :---: | :---: | :---: |
| Python Steganography Engine | `tests/test_steganography.py` | 11 | **PASSED** | 0.82s |
| Authenticated Encryption | `tests/test_encryption.py` | 7 | **PASSED** | 0.44s |
| Exact Hashing & Integrity | `tests/test_hashing.py` | 5 | **PASSED** | 0.12s |
| Image Quality & SSIM | `tests/test_image_quality.py` | 3 | **PASSED** | 0.35s |
| Flask REST API Routes | `tests/test_api.py` | 6 | **PASSED** | 0.74s |
| Live Hardhat Blockchain Integration | `tests/test_blockchain_service.py` | 4 | **PASSED** | 0.52s |
| Hardhat Solidity Smart Contract | `tests/test_contract.js` | 7 | **PASSED** | 2.10s |
| **Total Tests** | | **43** | **100% PASSED** | **5.09s** |

### Live Integration Checks Verified
1. **Hardhat Local EVM**: Running on port `8545`, Chain ID `31337`.
2. **StegoChainRegistry Contract**: Successfully compiled and deployed to address `0x5FbDB2315678afecb367f032d93F642f64180aa3`.
3. **Flask Server**: Running on `http://127.0.0.1:5000` with CORS enabled.
4. **Live API Endpoints**:
   - `GET /api/health` $\rightarrow$ `{"status": "HEALTHY", "service": "StegoChain API"}`
   - `GET /api/blockchain/status` $\rightarrow$ `{"online": true, "contract_deployed": true, "network_mode": "HARDHAT_LOCAL"}`
   - `GET /` $\rightarrow$ Successfully serves `index.html` dashboard.

---

## 3. How to Run & Demonstrate the Application

To present or test the project locally on Windows:

```powershell
# Open PowerShell in the project directory:
cd C:\Users\samee\.gemini\antigravity\scratch\stegochain

# Run the single-command demo launcher:
.\scripts\start_local_demo.ps1
```

Or run manual terminals:
- **Terminal 1**: `npx hardhat node`
- **Terminal 2**: `npm run deploy:local`
- **Terminal 3**: `python backend/app.py`
- **Browser**: Visit `http://127.0.0.1:5000`
