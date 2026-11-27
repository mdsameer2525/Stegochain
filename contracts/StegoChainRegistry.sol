// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title StegoChainRegistry
 * @dev Immutable on-chain registry for cryptographic image fingerprints.
 * Provides public, tamper-proof proof of existence and integrity for stego-images
 * without storing confidential payloads, messages, or keys on-chain.
 */
contract StegoChainRegistry {

    struct Record {
        bytes32 imageHash;   // SHA-256 digest of exact stego-image bytes
        address sender;      // Wallet address that submitted the registration
        uint256 timestamp;   // Blockchain block timestamp when registered
        bool exists;         // Flag indicating record existence
    }

    // Mapping from unique record identifier to Record struct
    mapping(bytes32 => Record) private _records;

    // Mapping from image hash to record identifier for reverse lookup
    mapping(bytes32 => bytes32) private _hashToRecordId;

    // Array of all registered record identifiers for read-only exploration
    bytes32[] private _recordIds;

    /**
     * @dev Emitted when a new image fingerprint is registered.
     * @param recordId Unique identifier for the transaction record
     * @param imageHash SHA-256 cryptographic digest of the image
     * @param sender Address of the registering entity
     * @param timestamp Block timestamp of registration
     */
    event ImageRegistered(
        bytes32 indexed recordId,
        bytes32 indexed imageHash,
        address indexed sender,
        uint256 timestamp
    );

    // Custom errors for gas efficiency and clear reverts
    error InvalidRecordId();
    error InvalidImageHash();
    error RecordAlreadyExists(bytes32 recordId);
    error RecordNotFound(bytes32 recordId);
    error IndexOutOfBounds(uint256 index, uint256 total);

    /**
     * @notice Registers a new image cryptographic fingerprint on-chain.
     * @param recordId Unique 32-byte identifier for this record.
     * @param imageHash 32-byte SHA-256 digest of the exact finalized image bytes.
     */
    function registerImage(bytes32 recordId, bytes32 imageHash) external {
        if (recordId == bytes32(0)) {
            revert InvalidRecordId();
        }
        if (imageHash == bytes32(0)) {
            revert InvalidImageHash();
        }
        if (_records[recordId].exists) {
            revert RecordAlreadyExists(recordId);
        }

        Record memory newRecord = Record({
            imageHash: imageHash,
            sender: msg.sender,
            timestamp: block.timestamp,
            exists: true
        });

        _records[recordId] = newRecord;
        _recordIds.push(recordId);

        // Save reverse lookup if not already mapped
        if (_hashToRecordId[imageHash] == bytes32(0)) {
            _hashToRecordId[imageHash] = recordId;
        }

        emit ImageRegistered(recordId, imageHash, msg.sender, block.timestamp);
    }

    /**
     * @notice Retrieves record details by record identifier.
     * @param recordId The unique identifier of the record.
     * @return imageHash The registered SHA-256 image digest.
     * @return sender The registering address.
     * @return timestamp The block timestamp of registration.
     */
    function getRecord(bytes32 recordId)
        external
        view
        returns (
            bytes32 imageHash,
            address sender,
            uint256 timestamp
        )
    {
        Record memory rec = _records[recordId];
        if (!rec.exists) {
            revert RecordNotFound(recordId);
        }
        return (rec.imageHash, rec.sender, rec.timestamp);
    }

    /**
     * @notice Checks if a record exists by record identifier.
     * @param recordId The identifier to query.
     * @return True if registered, false otherwise.
     */
    function recordExists(bytes32 recordId) external view returns (bool) {
        return _records[recordId].exists;
    }

    /**
     * @notice Returns the total count of registered records.
     * @return Total count.
     */
    function getRecordCount() external view returns (uint256) {
        return _recordIds.length;
    }

    /**
     * @notice Retrieves a record by its global array index (for paginated explorer views).
     * @param index Array index (0 <= index < recordCount).
     */
    function getRecordByIndex(uint256 index)
        external
        view
        returns (
            bytes32 recordId,
            bytes32 imageHash,
            address sender,
            uint256 timestamp
        )
    {
        if (index >= _recordIds.length) {
            revert IndexOutOfBounds(index, _recordIds.length);
        }
        bytes32 recId = _recordIds[index];
        Record memory rec = _records[recId];
        return (recId, rec.imageHash, rec.sender, rec.timestamp);
    }

    /**
     * @notice Finds a record by exact image hash.
     * @param imageHash The 32-byte SHA-256 digest to search for.
     */
    function getRecordByHash(bytes32 imageHash)
        external
        view
        returns (
            bytes32 recordId,
            address sender,
            uint256 timestamp,
            bool found
        )
    {
        bytes32 recId = _hashToRecordId[imageHash];
        if (recId == bytes32(0) || !_records[recId].exists) {
            return (bytes32(0), address(0), 0, false);
        }
        Record memory rec = _records[recId];
        return (recId, rec.sender, rec.timestamp, true);
    }
}
