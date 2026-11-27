"""StegoChain Universal Demo Launcher.

Starts the Hardhat local blockchain node, deploys the StegoChainRegistry
smart contract, and launches the Flask backend and cybersecurity dashboard.
Works across Windows, macOS, and Linux without PowerShell ExecutionPolicy restrictions.
"""

import os
import sys
import time
import socket
import subprocess
import webbrowser
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent
os.chdir(PROJECT_ROOT)

# Ensure local node runtime is in PATH if installed in user local appdata
local_node_path = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "node"
if local_node_path.exists():
    os.environ["PATH"] = f"{str(local_node_path)}{os.pathsep}{os.environ.get('PATH', '')}"


def is_port_open(host="127.0.0.1", port=8545, timeout=1.0) -> bool:
    """Check if a TCP port is currently open and listening."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        try:
            s.connect((host, port))
            return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            return False


def main():
    print("==========================================================")
    print("       STEGOCHAIN SECURE PLATFORM LAUNCHER")
    print("==========================================================")

    # 1. Start Hardhat Node if not running
    node_proc = None
    if not is_port_open("127.0.0.1", 8545):
        print("[1/3] Starting local Hardhat blockchain node on port 8545...")
        node_cmd = "npx.cmd" if sys.platform == "win32" else "npx"
        node_proc = subprocess.Popen(
            [node_cmd, "hardhat", "node"],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        print("Waiting for Hardhat node to initialize...", end="", flush=True)
        for _ in range(20):
            if is_port_open("127.0.0.1", 8545):
                print(" Ready!")
                break
            time.sleep(0.5)
            print(".", end="", flush=True)
        else:
            print("\nWarning: Blockchain node took longer than expected to start.")
    else:
        print("[1/3] Local Hardhat node is already running on port 8545.")

    # 2. Deploy Smart Contract
    print("[2/3] Deploying StegoChainRegistry smart contract to localhost...")
    node_cmd = "npx.cmd" if sys.platform == "win32" else "npx"
    try:
        deploy_res = subprocess.run(
            [node_cmd, "hardhat", "run", "scripts/deploy.js", "--network", "localhost"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            check=True
        )
        print(deploy_res.stdout.strip())
    except subprocess.CalledProcessError as e:
        print(f"Deployment notice: {e.stderr.strip() or e.stdout.strip()}")

    # 3. Launch Flask App
    print("[3/3] Starting Flask Backend & Cyber Dashboard on http://127.0.0.1:5000...")
    print("Opening web browser...")
    webbrowser.open("http://127.0.0.1:5000")

    from backend.app import create_app
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=False)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[*] StegoChain stopped by user.")
