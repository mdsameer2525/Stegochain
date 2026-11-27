const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  console.log("=== StegoChain Contract Deployment ===");
  const [deployer] = await hre.ethers.getSigners();
  console.log(`Deploying with account: ${deployer.address}`);

  const StegoChainRegistry = await hre.ethers.getContractFactory("StegoChainRegistry");
  console.log("Deploying StegoChainRegistry...");
  const registry = await StegoChainRegistry.deploy();
  await registry.waitForDeployment();

  const contractAddress = await registry.getAddress();
  console.log(`StegoChainRegistry successfully deployed to: ${contractAddress}`);

  const network = await hre.ethers.provider.getNetwork();
  console.log(`Network Name: ${network.name}, Chain ID: ${network.chainId}`);

  // Extract ABI from artifacts
  const artifactPath = path.join(__dirname, "../artifacts/contracts/StegoChainRegistry.sol/StegoChainRegistry.json");
  let abi = [];
  if (fs.existsSync(artifactPath)) {
    const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
    abi = artifact.abi;
  }

  const deploymentData = {
    contractAddress: contractAddress,
    deployerAddress: deployer.address,
    networkName: network.name,
    chainId: Number(network.chainId),
    deployedAt: new Date().toISOString(),
    abi: abi
  };

  // Write to backend
  const backendPath = path.join(__dirname, "../backend/blockchain_deployment.json");
  fs.writeFileSync(backendPath, JSON.stringify(deploymentData, null, 2));
  console.log(`Deployment metadata written to: ${backendPath}`);

  // Write to frontend
  const frontendPath = path.join(__dirname, "../frontend/js/contract_info.json");
  fs.writeFileSync(frontendPath, JSON.stringify(deploymentData, null, 2));
  console.log(`Deployment metadata written to: ${frontendPath}`);

  console.log("=== Deployment Complete ===");
}

main().catch((error) => {
  console.error("Deployment failed:", error);
  process.exitCode = 1;
});
