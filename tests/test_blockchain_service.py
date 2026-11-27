"""Live Blockchain Service Integration Tests against running Hardhat node."""

import uuid
import pytest
from backend.services.blockchain_service import BlockchainService
from backend.utils.errors import BlockchainError


@pytest.fixture
def blockchain():
    return BlockchainService(rpc_url="http://127.0.0.1:8545")


class TestBlockchainLiveIntegration:

    def test_node_status_and_contract_deployment(self, blockchain):
        """Verify node is online and contract is deployed."""
        status = blockchain.get_status()
        assert status["online"] is True
        assert status["chain_id"] == 31337
        assert status["contract_deployed"] is True
        assert status["contract_address"] == "0x5FbDB2315678afecb367f032d93F642f64180aa3"

    def test_register_and_retrieve_record(self, blockchain):
        """Test submitting real transaction to contract and reading record back."""
        record_id = "0x" + uuid.uuid4().hex + uuid.uuid4().hex
        image_hash = "0x" + uuid.uuid4().hex + uuid.uuid4().hex

        # Register
        receipt = blockchain.register_image(record_id, image_hash)
        assert receipt["status"] == "CONFIRMED"
        assert receipt["transaction_hash"].startswith("0x")
        assert receipt["block_number"] > 0

        # Retrieve by record_id
        rec = blockchain.get_record(record_id)
        assert rec is not None
        assert rec["image_hash"].lower() == image_hash.lower()
        assert rec["sender"].startswith("0x")
        assert rec["timestamp"] > 0

        # Reverse lookup by image_hash
        rev = blockchain.get_record_by_hash(image_hash)
        assert rev is not None
        assert rev["record_id"].lower() == record_id.lower()

    def test_duplicate_record_rejection(self, blockchain):
        """Smart contract must revert when duplicate recordId is registered."""
        record_id = "0x" + uuid.uuid4().hex + uuid.uuid4().hex
        image_hash = "0x" + uuid.uuid4().hex + uuid.uuid4().hex

        blockchain.register_image(record_id, image_hash)

        # Attempt to register again with same ID
        with pytest.raises(BlockchainError):
            blockchain.register_image(record_id, image_hash)

    def test_enumerate_all_records(self, blockchain):
        """Ensure get_all_records returns list of registered records."""
        records = blockchain.get_all_records()
        assert isinstance(records, list)
        assert len(records) >= 1
