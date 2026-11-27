# StegoChain Network Monitor — Option C implementation

## What's included
- Existing Windows neighbour-cache Wi-Fi/LAN observations remain in `/api/network/scan`.
- Flask request observations are recorded in memory by `record_server_request` and exposed at:
  - `GET /api/network/server-devices`
  - `GET /api/network/server-events`
- Two-replica educational CAP simulator:
  - `GET /api/network/cap/status`
  - `POST /api/network/cap/simulate` with actions `partition`, `heal`, `demo_read`, `demo_write`, `reset` and policy `CP` or `AP`.
- Network Monitor dashboard combines OS observations with Flask clients and provides CAP controls.

## Run
Use the same existing startup process:
1. `npm run node`
2. `npm run deploy:local`
3. `python backend/app.py`

Open `http://127.0.0.1:5000` and select **Network Monitor**.

## Testing Flask monitoring
1. Start StegoChain on the host computer.
2. From another device on the same network, open the host computer's LAN address and port 5000 (for example `http://HOST-LAN-IP:5000/`). Only do this on a network you own or are authorized to use.
3. Refresh the Network Monitor on the host. The remote device should appear under **Devices contacting Flask** after it requests a page or API route.
4. Register the observed device from the main inventory if you want it to show as trusted.

The Flask server must be reachable from the second device. Windows Firewall may need an appropriately scoped inbound rule for your private development network. Do not expose Flask's development server directly to the public internet.

## Important accuracy limits
- Windows `Get-NetNeighbor` / ARP cache is a partial observation source, not a complete Wi-Fi association list. Quiet clients may not appear. Complete Wi-Fi client inventory requires an authorized router/AP client-list integration; router model/API credentials are not assumed by this project.
- Flask monitoring sees only clients that actually send HTTP requests to this server. A device merely connected to Wi-Fi will not appear in this list.
- Flask request observations are held in memory and reset when the server restarts. They store IP, coarse client hint, request count, and last endpoint; they do not store request bodies, passwords, cookies, or query strings.
- IP/MAC addresses can change or be randomized. They are observations, not identity proof. Registration is a local trust label, not proof that a device is safe.
- The CAP panel is an educational two-replica state-machine simulation, not a production distributed database. CP-style rejects uncertain operations during a partition; AP-style can accept a write on one replica and expose potentially stale data until healing synchronizes replicas.
- Existing network-monitor endpoints remain restricted to the local computer. Remote clients can contact the ordinary Flask application, and those requests are observed, but they cannot access the local inventory/control API.

## Changed files
- `backend/app.py`
- `backend/routes/network_monitor_routes.py`
- `frontend/index.html`
- `frontend/js/network-monitor.js`
