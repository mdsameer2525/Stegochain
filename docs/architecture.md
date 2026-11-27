# StegoChain Technical Architecture & Design Specification

## 1. System Overview

**StegoChain** is designed as a three-tier modular application separating presentation, application logic, and distributed ledger storage:

```
┌─────────────────────────────────────────────────────────────┐
│                    PRESENTATION TIER                        │
│   HTML5 / CSS3 / Vanilla Modular JS (Cybersecurity Theme)    │
│   - Landing Page       - Hide / Embed        - Verify       │
│   - Security Dashboard - Extract / Decrypt   - Explorer     │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP / JSON / Multipart
┌──────────────────────────────▼──────────────────────────────┐
│                    APPLICATION TIER                         │
│                    Python 3.14 Flask                        │
│                                                             │
│   ┌────────────────────┐          ┌──────────────────────┐  │
│   │ Steganography      │          │ Encryption           │  │
│   │ (Pillow / NumPy)   │          │ (AES-GCM / scrypt)   │  │
│   └────────────────────┘          └──────────────────────┘  │
│   ┌────────────────────┐          ┌──────────────────────┐  │
│   │ Image Quality      │          │ Cryptographic        │  │
│   │ (MSE, PSNR, SSIM)  │          │ Hashing (SHA-256)    │  │
│   └────────────────────┘          └──────────────────────┘  │
│   ┌────────────────────┐          ┌──────────────────────┐  │
│   │ Steganalysis       │          │ Decentralized Storage│  │
│   │ (Chi-Square PoVs)  │          │ (IPFS Adapter)       │  │
│   └────────────────────┘          └──────────────────────┘  │
└──────────────────────────────┬──────────────────────────────┘
                               │ JSON-RPC (eth_sendTransaction, eth_call)
┌──────────────────────────────▼──────────────────────────────┐
│                    BLOCKCHAIN TIER                          │
│               Hardhat Local EVM (Chain 31337)               │
│               StegoChainRegistry Smart Contract             │
│   - registerImage(bytes32 recordId, bytes32 imageHash)      │
│   - getRecord(bytes32 recordId)                             │
│   - getRecordByHash(bytes32 imageHash)                      │
│   - getRecordCount() / getRecordByIndex(uint256)            │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Component Specifications

### 2.1 Steganography Engine (`backend/services/steganography.py`)
- **Encoding Scheme**: 1-bit Least Significant Bit (LSB) substitution.
- **Usable Channels**: R, G, B channels (channel indices 0, 1, 2).
- **Alpha Channel Handling**: In RGBA images, channel index 3 (alpha) is untouched to preserve transparency.
- **Header Structure**:
  - `0..5`: 6 bytes magic marker: `b'STEG01'` (`0x535445473031`)
  - `6..9`: 4 bytes big-endian unsigned integer (uint32) defining payload length.
- **Capacity Formula**:
  $$\text{Usable Capacity (Bytes)} = \left\lfloor \frac{\text{Width} \times \text{Height} \times 3}{8} \right\rfloor - 10$$

### 2.2 Authenticated Encryption Engine (`backend/services/encryption.py`)
- **Cipher**: AES-256-GCM (Galois/Counter Mode).
- **Key Derivation Function (KDF)**: `scrypt` ($N=16384, r=8, p=1$, key length = 32 bytes).
- **Salt**: 16 bytes cryptographically secure pseudo-random bytes (`os.urandom(16)`).
- **Nonce / IV**: 12 bytes fresh random bytes (`os.urandom(12)`).
- **Serialization Format**:
  `[Version (1B = 0x01)][Salt (16B)][Nonce (12B)][Ciphertext + 16B GCM Tag]`

### 2.3 Image Quality Metrics (`backend/services/image_quality.py`)
- **Mean Squared Error (MSE)**:
  $$MSE = \frac{1}{M \cdot N \cdot C} \sum_{x=1}^{M} \sum_{y=1}^{N} \sum_{c=1}^{C} \left( I_{\text{cover}}(x, y, c) - I_{\text{stego}}(x, y, c) \right)^2$$
- **Peak Signal-to-Noise Ratio (PSNR)**:
  $$PSNR = 10 \cdot \log_{10} \left( \frac{255^2}{MSE} \right) \quad (\text{if } MSE = 0 \implies PSNR = \infty)$$
- **Structural Similarity Index (SSIM)**: Wang et al. formulation computed across RGB channels.

### 2.4 Smart Contract (`contracts/StegoChainRegistry.sol`)
- **Solidity Version**: `^0.8.20`
- **Data Model**:
  ```solidity
  struct Record {
      bytes32 imageHash;
      address sender;
      uint256 timestamp;
      bool exists;
  }
  ```
- **State Storage**:
  - `mapping(bytes32 => Record) private _records;`
  - `mapping(bytes32 => bytes32) private _hashToRecordId;`
  - `bytes32[] private _recordIds;`
- **Events**:
  - `event ImageRegistered(bytes32 indexed recordId, bytes32 indexed imageHash, address indexed sender, uint256 timestamp);`

---

## 3. Data Flow Sequences

### 3.1 Embedding & Anchoring Sequence
```
User (Browser)          Flask Backend                  Stego & Crypto Services         Hardhat Contract
     │                        │                                   │                           │
     ├─ POST /embed ─────────►│                                   │                           │
     │  (Image, Msg, Pass)    ├─ encrypt_payload(Msg, Pass) ─────►│                           │
     │                        │◄─ Encrypted Payload (Bytes) ──────┤                           │
     │                        ├─ embed_payload(Cover, Payload) ──►│                           │
     │                        │◄─ Stego PNG + Metrics ────────────┤                           │
     │                        ├─ compute_sha256(Stego PNG) ──────►│                           │
     │                        │◄─ 0x...32-byte Hash ──────────────┤                           │
     │◄─ JSON (Image, Hash) ──┤                                   │                           │
     │                        │                                   │                           │
     ├─ POST /register ──────►│                                   │                           │
     │  (RecordId, Hash)      ├─ register_image(RecordId, Hash) ─────────────────────────────►│
     │                        │◄─ Tx Receipt (Block, TxHash) ─────────────────────────────────┤
     │◄─ Confirmed Receipt ───┤                                   │                           │
```
