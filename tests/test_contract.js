const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("StegoChainRegistry Smart Contract", function () {
  let registry;
  let owner;
  let addr1;
  let addr2;

  // Sample valid test identifiers
  const sampleRecordId = ethers.keccak256(ethers.toUtf8Bytes("record-test-001"));
  const sampleImageHash = ethers.sha256(ethers.toUtf8Bytes("stego-image-png-bytes-sample"));
  const zeroBytes32 = ethers.ZeroHash;

  beforeEach(async function () {
    [owner, addr1, addr2] = await ethers.getSigners();
    const StegoChainRegistry = await ethers.getContractFactory("StegoChainRegistry");
    registry = await StegoChainRegistry.deploy();
    await registry.waitForDeployment();
  });

  describe("Registration & Validation", function () {
    it("should successfully register an image fingerprint and emit ImageRegistered event", async function () {
      const tx = await registry.connect(addr1).registerImage(sampleRecordId, sampleImageHash);
      const receipt = await tx.wait();
      const block = await ethers.provider.getBlock(receipt.blockNumber);

      await expect(tx)
        .to.emit(registry, "ImageRegistered")
        .withArgs(sampleRecordId, sampleImageHash, addr1.address, block.timestamp);

      // Verify stored record
      const [storedHash, storedSender, storedTimestamp] = await registry.getRecord(sampleRecordId);
      expect(storedHash).to.equal(sampleImageHash);
      expect(storedSender).to.equal(addr1.address);
      expect(storedTimestamp).to.equal(block.timestamp);

      // Check recordExists helper
      expect(await registry.recordExists(sampleRecordId)).to.be.true;
    });

    it("should reject registration with zero recordId", async function () {
      await expect(
        registry.registerImage(zeroBytes32, sampleImageHash)
      ).to.be.revertedWithCustomError(registry, "InvalidRecordId");
    });

    it("should reject registration with zero imageHash", async function () {
      await expect(
        registry.registerImage(sampleRecordId, zeroBytes32)
      ).to.be.revertedWithCustomError(registry, "InvalidImageHash");
    });

    it("should reject duplicate record identifiers", async function () {
      await registry.registerImage(sampleRecordId, sampleImageHash);

      const duplicateHash = ethers.sha256(ethers.toUtf8Bytes("different-image-bytes"));
      await expect(
        registry.registerImage(sampleRecordId, duplicateHash)
      ).to.be.revertedWithCustomError(registry, "RecordAlreadyExists");
    });
  });

  describe("Retrieval and Enumeration", function () {
    it("should revert when querying a nonexistent record", async function () {
      const unknownId = ethers.keccak256(ethers.toUtf8Bytes("unknown-record"));
      await expect(registry.getRecord(unknownId)).to.be.revertedWithCustomError(
        registry,
        "RecordNotFound"
      );
      expect(await registry.recordExists(unknownId)).to.be.false;
    });

    it("should track record count and allow index-based exploration", async function () {
      expect(await registry.getRecordCount()).to.equal(0);

      const id1 = ethers.keccak256(ethers.toUtf8Bytes("id-1"));
      const hash1 = ethers.sha256(ethers.toUtf8Bytes("hash-1"));
      const id2 = ethers.keccak256(ethers.toUtf8Bytes("id-2"));
      const hash2 = ethers.sha256(ethers.toUtf8Bytes("hash-2"));

      await registry.connect(addr1).registerImage(id1, hash1);
      await registry.connect(addr2).registerImage(id2, hash2);

      expect(await registry.getRecordCount()).to.equal(2);

      const [retId0, retHash0, retSender0] = await registry.getRecordByIndex(0);
      expect(retId0).to.equal(id1);
      expect(retHash0).to.equal(hash1);
      expect(retSender0).to.equal(addr1.address);

      const [retId1, retHash1, retSender1] = await registry.getRecordByIndex(1);
      expect(retId1).to.equal(id2);
      expect(retHash1).to.equal(hash2);
      expect(retSender1).to.equal(addr2.address);

      // Out of bounds index
      await expect(registry.getRecordByIndex(2)).to.be.revertedWithCustomError(
        registry,
        "IndexOutOfBounds"
      );
    });

    it("should support reverse lookup by image hash", async function () {
      await registry.connect(addr1).registerImage(sampleRecordId, sampleImageHash);

      const [recId, sender, timestamp, found] = await registry.getRecordByHash(sampleImageHash);
      expect(found).to.be.true;
      expect(recId).to.equal(sampleRecordId);
      expect(sender).to.equal(addr1.address);
      expect(timestamp).to.be.greaterThan(0);

      const unknownHash = ethers.sha256(ethers.toUtf8Bytes("nonexistent-hash"));
      const [, , , notFound] = await registry.getRecordByHash(unknownHash);
      expect(notFound).to.be.false;
    });
  });
});
