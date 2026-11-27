<#
.SYNOPSIS
  StegoChain One-Click Local Demonstration Launcher for Windows.
.DESCRIPTION
  Starts the local Hardhat node, deploys the StegoChainRegistry smart contract,
  and launches the Flask backend and cybersecurity dashboard.
#>

$ErrorActionPreference = "Stop"

# Ensure local node runtime is in PATH
$localNodePath = "$env:LOCALAPPDATA\Programs\node"
if (Test-Path $localNodePath) {
    if ($env:PATH -notlike "*$localNodePath*") {
        $env:PATH = "$localNodePath;$env:PATH"
    }
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "       STEGOCHAIN LOCAL DEMONSTRATION LAUNCHER" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

# Step 1: Check if Hardhat node is running on port 8545
$nodeRunning = $false
try {
    $tcp = New-Object System.Net.Sockets.TcpClient
    $tcp.Connect("127.0.0.1", 8545)
    $tcp.Close()
    $nodeRunning = $true
} catch {
    $nodeRunning = $false
}

if (-not $nodeRunning) {
    Write-Host "[1/3] Starting local Hardhat blockchain node in background..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$env:PATH = '$localNodePath;`$env:PATH'; Set-Location '$projectRoot'; npx hardhat node"
    Write-Host "Waiting 5 seconds for node to initialize..."
    Start-Sleep -Seconds 5
} else {
    Write-Host "[1/3] Local Hardhat node is already running on port 8545." -ForegroundColor Green
}

# Step 2: Deploy StegoChainRegistry Contract
Write-Host "[2/3] Deploying StegoChainRegistry smart contract..." -ForegroundColor Yellow
& npx hardhat run scripts/deploy.js --network localhost

# Step 3: Start Flask Server
Write-Host "[3/3] Starting Flask Application on http://127.0.0.1:5000..." -ForegroundColor Green
Write-Host "Opening web browser..."
Start-Process "http://127.0.0.1:5000"

python backend/app.py
