/* StegoChain Cyber Network Monitor — real local observations, no simulated device list. */
(function () {
  const NetworkMonitor = {
    devices: [],
    active: false,
    scanning: false,
    filter: "all",
    lastScanAt: 0,
    refreshTimer: null,
    seen: new Map(),

    init() {
      const scanBtn = document.getElementById("nm-scan-btn");
      const refreshBtn = document.getElementById("nm-refresh-btn");
      const clearBtn = document.getElementById("nm-clear-log");
      if (!scanBtn) return;
      scanBtn.addEventListener("click", () => this.scan(true));
      refreshBtn?.addEventListener("click", () => this.scan(false));
      clearBtn?.addEventListener("click", () => {
        const log = document.getElementById("nm-activity-log");
        if (log) log.replaceChildren();
      });
      document.getElementById("nm-cap-partition")?.addEventListener("click", () => this.capAction("partition"));
      document.getElementById("nm-cap-heal")?.addEventListener("click", () => this.capAction("heal"));
      document.getElementById("nm-cap-read")?.addEventListener("click", () => this.capAction("demo_read"));
      document.getElementById("nm-cap-write")?.addEventListener("click", () => this.capAction("demo_write"));
      document.getElementById("nm-cap-reset")?.addEventListener("click", () => this.capAction("reset"));
      this.refreshCap();
      document.querySelectorAll("[data-nm-filter]").forEach((button) => {
        button.addEventListener("click", () => {
          this.filter = button.dataset.nmFilter || "all";
          document.querySelectorAll("[data-nm-filter]").forEach((b) => b.classList.toggle("is-active", b === button));
          this.renderDevices();
        });
      });
      this.refreshTimer = window.setInterval(() => {
        if (this.active && !this.scanning) this.scan(false, true);
      }, 20000);
    },

    activate() {
      this.active = true;
      if (!this.lastScanAt || Date.now() - this.lastScanAt > 15000) this.scan(false);
    },

    deactivate() { this.active = false; },

    async scan(includeBluetooth = false, silent = false) {
      if (this.scanning) return;
      this.scanning = true;
      const button = document.getElementById("nm-scan-btn");
      const state = document.getElementById("nm-network-state");
      if (button) {
        button.disabled = true;
        button.innerHTML = '<span class="nm-spin">⟳</span> Scanning…';
      }
      if (state) {
        state.classList.add("is-scanning");
        state.innerHTML = "<i></i> Scanning";
      }
      if (!silent) this.addLog("Scan requested" + (includeBluetooth ? " (Wi-Fi/LAN + Bluetooth LE)" : " (Wi-Fi/LAN cache)"), "info");
      try {
        const response = await fetch(`/api/network/scan?bluetooth=${includeBluetooth ? "1" : "0"}`, { cache: "no-store" });
        const data = await response.json();
        if (!response.ok || !data.success) throw new Error(data.error || `Scan failed (${response.status})`);
        const serverResponse = await fetch("/api/network/server-devices", { cache: "no-store" });
        const serverData = serverResponse.ok ? await serverResponse.json() : { devices: [] };
        const previousBluetooth = this.devices.filter(d => d.source === "bluetooth" && Number.isFinite(Date.parse(d.last_seen || "")) && (Date.now() - Date.parse(d.last_seen)) < 45000);
        const wifiDevices = Array.isArray(data.devices) ? data.devices : [];
        const flaskDevices = Array.isArray(serverData.devices) ? serverData.devices : [];
        this.devices = [...wifiDevices, ...flaskDevices];
        this.renderServerDevices(flaskDevices);
        if (!data.bluetooth_scanned && previousBluetooth.length) {
          const currentIds = new Set(this.devices.map(d => d.id || d.device_id));
          this.devices.push(...previousBluetooth.filter(d => !currentIds.has(d.id || d.device_id)));
        }
        this.lastScanAt = Date.now();
        this.render(data);
        this.logChanges(this.devices);
        this.renderWarnings(data.warnings || []);
        if (state) {
          state.classList.remove("is-scanning");
          state.innerHTML = `<i></i> ${data.connections?.wifi_connected ? "Wi-Fi active" : "Monitor ready"}`;
        }
        const stamp = new Date(data.timestamp || Date.now()).toLocaleTimeString();
        const last = document.getElementById("nm-last-scan");
        if (last) last.textContent = `Last scan ${stamp}`;
        const radarStatus = document.getElementById("nm-radar-status");
        if (radarStatus) radarStatus.textContent = data.bluetooth_scanned ? "BLE SCANNED" : "PASSIVE VIEW";
        if (!silent && window.App?.toast) window.App.toast(`Updated ${this.devices.length} device observations.`, "success");
      } catch (error) {
        if (state) {
          state.classList.remove("is-scanning");
          state.innerHTML = "<i></i> Scan unavailable";
        }
        this.renderWarnings([error.message || "Unable to read network observations. Check that the Flask backend is running."]);
        if (!silent && window.App?.toast) window.App.toast("Network scan failed. Check the Flask terminal.", "danger");
      } finally {
        this.scanning = false;
        if (button) {
          button.disabled = false;
          button.innerHTML = '<span aria-hidden="true">⟳</span> Scan Network + Bluetooth';
        }
      }
    },

    render(data) {
      const counts = {
        total: this.devices.length,
        registered: this.devices.filter(d => d.registered).length,
        unregistered: this.devices.filter(d => !d.registered).length,
        wifi: this.devices.filter(d => d.source === "wifi").length,
        lan: this.devices.filter(d => d.source === "lan").length,
        hotspot: this.devices.filter(d => d.source === "hotspot").length,
        bluetooth: this.devices.filter(d => d.source === "bluetooth").length,
        flask: this.devices.filter(d => d.source === "flask").length
      };
      this.setText("nm-total-count", counts.total);
      this.setText("nm-registered-count", counts.registered);
      this.setText("nm-unknown-count", counts.unregistered);
      this.setText("nm-bluetooth-count", counts.bluetooth);
      this.setText("nm-device-heading-count", `(${this.devices.length})`);
      this.setText("nm-wifi-count", counts.wifi);
      this.setText("nm-lan-count", counts.lan);
      this.setText("nm-hotspot-count", counts.hotspot);
      this.setText("nm-bt-overview", counts.bluetooth);
      this.setText("nm-server-count", `${counts.flask} CLIENTS`);
      const connections = data.connections || {};
      const adapters = Array.isArray(connections.interfaces) ? connections.interfaces : [];
      const summary = document.getElementById("nm-adapter-summary");
      if (summary) {
        const up = adapters.filter(a => String(a.status).toLowerCase() === "up");
        summary.textContent = up.length ? `Active adapters: ${up.map(a => a.name).join(", ")}` : "No active adapter details reported by the operating system.";
      }
      this.renderDevices();
      this.renderMap();
      this.renderRadar();
    },

    renderDevices() {
      const body = document.getElementById("nm-device-rows");
      if (!body) return;
      let rows = this.devices.slice();
      if (this.filter === "wifi") rows = rows.filter(d => ["wifi", "hotspot", "lan"].includes(d.source));
      if (this.filter === "bluetooth") rows = rows.filter(d => d.source === "bluetooth");
      if (this.filter === "unknown") rows = rows.filter(d => !d.registered);
      if (!rows.length) {
        body.innerHTML = '<tr><td colspan="3" class="nm-empty">No devices match this filter. Try another scan or filter.</td></tr>';
        return;
      }
      body.innerHTML = rows.map((d) => {
        const isSelf = d.source === "self";
        const statusClass = d.registered ? "registered" : "unknown";
        const sourceIcon = d.source === "bluetooth" ? "ᛒ" : ["wifi", "hotspot"].includes(d.source) ? "⌁" : d.source === "self" ? "⌂" : "⌘";
        const name = this.displayName(d);
        const address = d.ip_address || d.bluetooth_id || d.mac_address || "Address unavailable";
        const distance = d.distance_label && d.distance_label !== "Not available" ? ` · ${d.distance_label}` : "";
        const register = !d.registered && !isSelf ? `<button class="nm-register-btn" data-register-device="${this.escape(d.device_id || d.id)}" data-register-name="${this.escape(name)}">Register</button>` : `<span class="nm-status-tag ${statusClass}"><i></i>${d.registered ? "Registered" : "Unregistered"}</span>`;
        return `<tr class="${statusClass}"><td><div class="nm-device-cell"><span class="nm-device-glyph ${statusClass}">${sourceIcon}</span><span><strong>${this.escape(name)}</strong><small>${this.escape(d.connection_type || "Unknown connection")}${this.escape(distance)}</small></span></div></td><td><span class="nm-address">${this.escape(address)}</span>${d.rssi_dbm !== null && d.rssi_dbm !== undefined ? `<small class="nm-rssi">RSSI ${this.escape(d.rssi_dbm)} dBm</small>` : ""}</td><td>${register}</td></tr>`;
      }).join("");
      body.querySelectorAll("[data-register-device]").forEach(button => {
        button.addEventListener("click", () => this.registerDevice(button.dataset.registerDevice, button.dataset.registerName));
      });
    },

    renderMap() {
      const links = document.getElementById("nm-links");
      const nodes = document.getElementById("nm-nodes");
      if (!links || !nodes) return;
      links.replaceChildren(); nodes.replaceChildren();
      const list = this.devices.filter(d => d.source !== "self").slice(0, 18);
      const svgNS = "http://www.w3.org/2000/svg";
      const cx = 400, cy = 250;
      list.forEach((device, i) => {
        const angle = (-Math.PI / 2) + (2 * Math.PI * i / Math.max(list.length, 1));
        const rx = 205 + (i % 3) * 20;
        const ry = 155 + (i % 2) * 18;
        const x = cx + Math.cos(angle) * rx;
        const y = cy + Math.sin(angle) * ry;
        const color = device.registered ? "#00e6a8" : "#ff4b67";
        const line = document.createElementNS(svgNS, "line");
        line.setAttribute("x1", cx); line.setAttribute("y1", cy); line.setAttribute("x2", x); line.setAttribute("y2", y);
        line.setAttribute("class", `nm-link-line ${device.registered ? "is-registered" : "is-unknown"}`);
        line.setAttribute("stroke", color); links.appendChild(line);
        const group = document.createElementNS(svgNS, "g");
        group.setAttribute("class", `nm-node ${device.registered ? "is-registered" : "is-unknown"}`);
        group.setAttribute("transform", `translate(${x} ${y})`);
        const title = document.createElementNS(svgNS, "title");
        title.textContent = `${this.displayName(device)} — ${device.registered ? "Registered" : "Unregistered"} — ${device.connection_type || "Connection unknown"}`;
        group.appendChild(title);
        const pulse = document.createElementNS(svgNS, "circle");
        pulse.setAttribute("r", "17"); pulse.setAttribute("fill", color); pulse.setAttribute("fill-opacity", ".09"); pulse.setAttribute("stroke", color); pulse.setAttribute("stroke-width", "1.5");
        const dot = document.createElementNS(svgNS, "circle");
        dot.setAttribute("r", "5.5"); dot.setAttribute("fill", color); dot.setAttribute("filter", "url(#nm-soft-glow)");
        group.append(pulse, dot); nodes.appendChild(group);
      });
    },

    renderRadar() {
      const group = document.getElementById("nm-radar-points");
      if (!group) return;
      group.replaceChildren();
      const bluetooth = this.devices.filter(d => d.source === "bluetooth").slice(0, 12);
      const ns = "http://www.w3.org/2000/svg";
      bluetooth.forEach((device, i) => {
        const rssi = device.rssi_dbm === null || device.rssi_dbm === undefined || device.rssi_dbm === "" ? NaN : Number(device.rssi_dbm);
        const radius = Number.isFinite(rssi) ? Math.max(22, Math.min(100, 115 + rssi)) : 35 + (i % 3) * 27;
        const angle = i * 2.399963 + 0.7;
        const x = 160 + Math.cos(angle) * radius;
        const y = 110 + Math.sin(angle) * radius * 0.72;
        const dot = document.createElementNS(ns, "circle");
        dot.setAttribute("cx", x); dot.setAttribute("cy", y); dot.setAttribute("r", "4");
        dot.setAttribute("class", `nm-radar-point ${device.registered ? "is-registered" : "is-unknown"}`);
        const title = document.createElementNS(ns, "title"); title.textContent = `${this.displayName(device)}${Number.isFinite(rssi) ? `, ${rssi} dBm` : ""}`;
        dot.appendChild(title); group.appendChild(dot);
      });
    },

    async registerDevice(deviceId, label) {
      if (!deviceId) return;
      if (!window.confirm(`Register “${label || "this device"}” as trusted on this computer?`)) return;
      try {
        const response = await fetch("/api/network/register", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ device_id: deviceId, label })
        });
        const data = await response.json();
        if (!response.ok || !data.success) throw new Error(data.error || "Registration failed");
        if (window.App?.toast) window.App.toast(`${label || "Device"} registered as trusted.`, "success");
        const registeredDevice = this.devices.find(d => (d.id || d.device_id) === deviceId);
        await this.scan(registeredDevice?.source === "bluetooth", true);
      } catch (error) {
        if (window.App?.toast) window.App.toast(error.message || "Could not register device.", "danger");
      }
    },

    logChanges(devices) {
      devices.forEach(d => {
        const key = d.id || d.device_id;
        if (!key) return;
        const status = d.registered ? "registered" : "unregistered";
        const fingerprint = `${d.name}|${d.ip_address}|${d.connection_type}|${status}|${d.rssi_dbm}`;
        if (this.seen.get(key) !== fingerprint) {
          this.seen.set(key, fingerprint);
          this.addLog(`${this.displayName(d)} · ${d.connection_type || "connection unknown"}${d.ip_address ? ` · ${d.ip_address}` : ""}${d.distance_label && d.distance_label !== "Not available" ? ` · ${d.distance_label}` : ""} · ${status}`, d.registered ? "good" : "warn");
        }
      });
    },

    addLog(message, type = "info") {
      const log = document.getElementById("nm-activity-log");
      if (!log) return;
      const line = document.createElement("div");
      line.className = `nm-log-line ${type}`;
      const time = document.createElement("time"); time.textContent = new Date().toLocaleTimeString([], { hour12: false });
      const text = document.createElement("span"); text.textContent = message;
      line.append(time, text); log.prepend(line);
      while (log.children.length > 80) log.lastElementChild.remove();
    },

    renderWarnings(warnings) {
      const box = document.getElementById("nm-warning-box");
      if (!box) return;
      const items = Array.isArray(warnings) ? warnings.filter(Boolean) : [];
      box.hidden = items.length === 0;
      box.replaceChildren();
      items.forEach(message => {
        const item = document.createElement("div"); item.className = "nm-warning-item"; item.textContent = message; box.appendChild(item);
      });
    },

    async renderServerDevices(devices) {
      const body = document.getElementById("nm-server-rows");
      if (!body) return;
      if (!devices.length) {
        body.innerHTML = '<tr><td colspan="3" class="nm-empty">No remote device has contacted Flask yet.</td></tr>';
        return;
      }
      body.innerHTML = devices.map(d => {
        const status = d.registered ? "registered" : "unknown";
        const tag = `<span class="nm-status-tag ${status}"><i></i>${d.registered ? "Registered" : "Unregistered"}</span>`;
        return `<tr class="${status}"><td><strong>${this.escape(d.name || "Server client")}</strong><small>${this.escape(d.ip_address || "IP unavailable")} · ${this.escape(d.client_hint || "Client")}</small></td><td><span class="nm-address">${this.escape(d.last_endpoint || "—")}</span><small>${this.escape(d.request_count || 0)} requests</small></td><td>${tag}</td></tr>`;
      }).join("");
    },

    async capAction(action) {
      try {
        const policy = document.getElementById("nm-cap-policy")?.value || "CP";
        const response = await fetch("/api/network/cap/simulate", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action, policy })
        });
        const data = await response.json();
        if (!response.ok || !data.success) throw new Error(data.error || "CAP simulation failed");
        this.renderCap(data.cap);
        this.addLog(`CAP demo: ${data.cap.last_decision}`, "info");
      } catch (error) {
        this.renderWarnings([error.message || "CAP simulator unavailable."]);
      }
    },

    async refreshCap() {
      try {
        const response = await fetch("/api/network/cap/status", { cache: "no-store" });
        const data = await response.json();
        if (response.ok && data.success) this.renderCap(data.cap);
      } catch (_) { /* Keep static explanatory text if backend is unavailable. */ }
    },

    renderCap(cap) {
      if (!cap) return;
      this.setText("nm-cap-state", cap.partitioned ? "PARTITION ACTIVE" : "CONNECTED");
      this.setText("nm-cap-a", `Available · v${cap.replicas?.A?.version ?? 1}`);
      this.setText("nm-cap-b", `${cap.replicas?.B?.available ? "Available" : "Unavailable"} · v${cap.replicas?.B?.version ?? 1}`);
      this.setText("nm-cap-decision", cap.last_decision || "NORMAL");
      this.setText("nm-cap-explanation", cap.explanation || "");
      const policy = document.getElementById("nm-cap-policy");
      if (policy && policy.value !== cap.policy) policy.value = cap.policy;
      const partition = document.getElementById("nm-cap-partition");
      if (partition) partition.textContent = cap.partitioned ? "Partition active" : "Simulate partition";
    },

    displayName(device) {
      if (device.name && device.name !== "Network device") return device.name;
      const mac = device.mac_address || device.bluetooth_id || "";
      return mac ? `Device · ${mac.slice(-5)}` : "Unidentified device";
    },

    setText(id, value) { const el = document.getElementById(id); if (el) el.textContent = String(value); },
    escape(value) { return String(value ?? "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]); }
  };
  window.NetworkMonitor = NetworkMonitor;
})();
