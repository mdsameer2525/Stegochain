# Apply the StegoChain Cyber Network Monitor patch (Windows)

This is a patch for your existing project, not a replacement project. It keeps your current `node_modules`, Hardhat deployment metadata, uploads, and local test files intact.

## 1. Back up first

Copy your existing folder somewhere safe, or at minimum make a copy of `frontend/index.html` and `backend/app.py`.

## 2. Apply the patch

Extract `stegochain_network_monitor_patch.zip` **directly into**:

`C:\Users\samee\.gemini\antigravity\scratch\stegochain`

When Windows asks whether to replace existing files, choose **Replace** for the files in the patch. The patch only contains the modified/new source files and this guide; it does not include `node_modules` or blockchain deployment metadata.

## 3. Install the optional Bluetooth dependency

In PowerShell:

```powershell
cd "$HOME\.gemini\antigravity\scratch\stegochain"
python -m pip install -r requirements.txt
```

The `bleak` package is optional and Windows-only in `requirements.txt`. If it cannot install, the Wi-Fi/LAN portion can still run; the dashboard will show a warning for Bluetooth.

## 4. Start the project

Keep your existing workflow:

1. `npm run node` — terminal 1
2. `npm run deploy:local` — terminal 2
3. `python backend/app.py` — terminal 3

Or use your existing launcher if it worked before.

Open `http://127.0.0.1:5000`, then click **Network Monitor** in the top navigation. Press **Scan Network + Bluetooth** for a Wi-Fi/LAN neighbour-cache read plus a short Bluetooth LE scan.

## Accuracy and privacy notes

- LAN/Wi-Fi devices are read from the Windows neighbour cache. This is not a complete router client list and may omit quiet devices.
- Bluetooth scanning finds nearby BLE advertisements; those devices are not necessarily connected or paired.
- Only Bluetooth can show a rough RSSI-based distance estimate. It is not accurate ranging; LAN/Wi-Fi distance is displayed as unavailable.
- The network-monitor API accepts requests from the local computer only. The app does not sweep arbitrary IP ranges.
- “Unregistered” means not trusted in this local dashboard, not that the device is malicious.
- Registered device labels are stored locally in `backend/network_registry.json` after you register something.
