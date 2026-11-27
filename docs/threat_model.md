# StegoChain Threat Model & Security Architecture

## 1. Executive Summary

This document presents the security threat model for **StegoChain**, an academic platform combining LSB image steganography, AES-256-GCM authenticated encryption, and Ethereum-compatible blockchain integrity verification.

The threat model evaluates the system using the **STRIDE** methodology (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege) and defines assets, trust boundaries, attacker profiles, and residual risks.

---

## 2. Assets and Trust Boundaries

### 2.1 Critical Assets
1. **Confidential Plaintext**: Secret messages transmitted between sender and recipient.
2. **User Passphrases**: Secret credentials used for cryptographic key derivation.
3. **Derived AES Keys & Nonces**: Transient keys and IVs used in authenticated encryption.
4. **Finalized Stego-Image Bytes**: The pixel data and metadata forming the exact byte sequence of the stego PNG.
5. **Image Fingerprints (SHA-256 Digests)**: 32-byte cryptographic hashes anchored on-chain.
6. **Smart Contract Registry State**: Immutable record mappings `(recordId => imageHash, sender, timestamp)`.

### 2.2 Trust Boundaries
- **Boundary 1 (User / Browser Client)**: Passphrase entry, file selection, preview generation.
- **Boundary 2 (Client / Backend Network)**: Multipart file uploads, JSON API responses over HTTP/HTTPS.
- **Boundary 3 (Backend Application Runtime)**: In-memory cryptographic operations (scrypt, AES-GCM), LSB pixel manipulation.
- **Boundary 4 (Backend / Blockchain JSON-RPC)**: Ethereum transactions, RPC calls (`eth_sendTransaction`, `eth_call`).
- **Boundary 5 (Decentralized Storage / IPFS)**: Public distributed content-addressed network.

---

## 3. Threat Analysis (STRIDE)

| Threat Category | Threat Description | Attacker Objective | Mitigations Implemented in StegoChain |
| :--- | :--- | :--- | :--- |
| **Spoofing** | Attacker claims an image was registered by a specific party or creates a fake record ID. | Misattribute source or impersonate authentic sender. | On-chain registration records the cryptographic `msg.sender` address from the signing wallet; contracts reject duplicate record IDs. |
| **Tampering** | Man-in-the-middle modifies image pixels, changes metadata, or flips ciphertext bits. | Alter hidden message or corrupt file without detection. | **Authenticated Encryption (AES-GCM)** detects any flipped bit in ciphertext/tag; **Exact-File SHA-256** detects single-byte file alteration (`MISMATCH`). |
| **Repudiation** | Sender denies having registered a specific stego-image fingerprint at a given time. | Escape accountability for published image. | Blockchain consensus writes `(recordId, imageHash, sender, block.timestamp)` to the immutable distributed ledger. |
| **Information Disclosure** | Passive eavesdropper intercepts network traffic, reads blockchain state, or accesses logs. | Read secret message or extract encryption keys. | **Zero on-chain plaintext**: Smart contract never receives messages or keys; keys are never logged; payloads are encrypted before embedding. |
| **Denial of Service** | Attacker uploads huge files (gigabytes) or bombards LSB encoder with oversized payloads. | Exhaust server memory or CPU resources. | `MAX_CONTENT_LENGTH` enforced at 16 MB; strict capacity check calculates bounds *before* modifying pixels; rejects oversized payloads immediately. |
| **Elevation of Privilege** | Path traversal attacks (`../../`) in file uploads or file download IDs. | Read/write arbitrary server files. | `secure_filename()` sanitization; UUID-based randomized server-side file naming; sandboxed upload/temp directories. |

---

## 4. Attack Vectors & Mitigations

### 4.1 Cryptographic Attacks

#### A. Brute-Force Password Guessing
- **Risk**: Low-entropy user passphrases can be cracked via offline dictionary attacks.
- **Mitigation**: StegoChain employs **scrypt** with calibrated cost parameters ($N=16384, r=8, p=1$) and unique 128-bit random salts per operation. This imposes high memory and CPU costs on offline cracking. A password strength indicator advises users on entropy.

#### B. Nonce Reuse in AES-GCM
- **Risk**: In AES-GCM, reusing a nonce with the same key destroys confidentiality and allows message forgery.
- **Mitigation**: StegoChain generates a fresh 96-bit cryptographically secure random nonce (`os.urandom(12)`) on *every* encryption call. Nonces are never static.

#### C. Chosen Ciphertext Attacks (CCA)
- **Risk**: Attacker alters bytes in the stego-image to induce predictable changes in decrypted plaintext.
- **Mitigation**: AES-256-GCM uses a 128-bit Galois authentication tag. Decryption strictly enforces authentication; any altered byte causes `InvalidTag` and yields a generic error without padding or plaintext leaks.

---

### 4.2 Steganographic & Image Attacks

#### A. Statistical Steganalysis
- **Risk**: 1-bit LSB substitution alters pixel value pairs $(2k, 2k+1)$, which can be detected by Chi-Square or Sample Pair Analysis.
- **Mitigation**: StegoChain provides an integrated baseline Chi-Square steganalysis module that estimates embedding likelihood and explicitly informs the user that LSB is *not* undetectable to statistical tools.

#### B. Lossy Transcoding & Recompression
- **Risk**: Intermediary platforms (e.g. WhatsApp, Twitter, Discord) recompress PNG images to lossy JPEG or WebP, destroying LSB data.
- **Mitigation**: The system requires lossless PNG. Documentation and UI warnings explicitly explain that lossy conversion destroys hidden payloads and breaks SHA-256 hashes.

---

### 4.3 Blockchain & Smart Contract Security

#### A. Front-Running & Duplicate Registration
- **Risk**: An attacker observes an image hash in the mempool and attempts to register it first with their own record ID.
- **Mitigation**: `StegoChainRegistry` prevents duplicate `recordId` reuse and maintains reverse lookup mappings (`_hashToRecordId`). In academic demonstrations, transactions are mined on the local Hardhat node.

#### B. On-Chain Data Leakage
- **Risk**: Accidental publication of confidential messages or encryption keys on a public blockchain.
- **Mitigation**: StegoChain's smart contract interface *only* accepts `bytes32 recordId` and `bytes32 imageHash`. The Solidity ABI cannot accept text or keys.

---

## 5. Residual Risks

1. **Compromised Endpoints**: If the sender or recipient computer is infected with keylogger or screen-scraping malware, keys and plaintexts can be captured at the application level.
2. **Channel Destruction**: An active adversary who cannot read the encrypted payload can still destroy it by simply recompressing or cropping the image.
3. **Passphrase Forgetfulness**: AES-256-GCM does not have a "backdoor" or recovery mechanism. If the sender forgets the passphrase, the hidden message is permanently irrecoverable.
