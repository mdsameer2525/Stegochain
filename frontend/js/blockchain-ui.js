/**
 * Blockchain UI Module.
 * Manages image integrity verification, blockchain status, and explorer views.
 */

const BlockchainUI = {
  currentVerifyFile: null,

  init() {
    this.bindEvents();
    this.refreshStatus();
    this.refreshDashboard();
  },

  bindEvents() {
    // 1. Verify Dropzone
    const verifyDropzone = document.getElementById("verify-dropzone");
    const verifyInput = document.getElementById("verify-input");
    if (verifyDropzone && verifyInput) {
      StegoUI.setupDropzone(verifyDropzone, verifyInput, (file) => this.handleVerifyFileSelected(file));
    }

    // 2. Verify Submit Button
    const btnVerify = document.getElementById("btn-verify-action");
    if (btnVerify) {
      btnVerify.addEventListener("click", () => this.handleVerifySubmit());
    }

    // 3. Refresh Explorer Button
    const btnRefreshExplorer = document.getElementById("btn-refresh-explorer");
    if (btnRefreshExplorer) {
      btnRefreshExplorer.addEventListener("click", () => this.loadExplorerRecords());
    }

    // 4. Search Explorer Filter
    const searchInput = document.getElementById("explorer-search-input");
    if (searchInput) {
      searchInput.addEventListener("input", (e) => this.filterExplorerRecords(e.target.value));
    }
  },

  async refreshStatus() {
    try {
      const res = await API.getBlockchainStatus();
      const status = res.status;
      const dot = document.getElementById("nav-status-dot");
      const label = document.getElementById("nav-status-label");

      if (status.online) {
        dot.className = "status-dot online";
        label.textContent = `Hardhat (Chain ${status.chain_id || 31337})`;
        document.getElementById("dash-network-name").textContent = status.network_mode;
        document.getElementById("dash-block-height").textContent = `#${status.block_number || 0}`;
        document.getElementById("dash-contract-addr").textContent = status.contract_address || "Not Deployed";
      } else {
        dot.className = "status-dot";
        label.textContent = "Offline (Local Demo)";
        document.getElementById("dash-network-name").textContent = "OFFLINE (Local Demo)";
        document.getElementById("dash-block-height").textContent = "N/A";
        document.getElementById("dash-contract-addr").textContent = status.contract_address || "None";
      }
    } catch (e) {
      console.warn("Failed to update blockchain status:", e);
    }
  },

  async refreshDashboard() {
    this.refreshStatus();
    try {
      const res = await API.getBlockchainRecords();
      const records = res.records || [];
      document.getElementById("dash-total-records").textContent = records.length;
      document.getElementById("dash-verified-count").textContent = records.length;
      this.renderRecentActivity(records);
    } catch (e) {
      document.getElementById("dash-total-records").textContent = "0";
      this.renderRecentActivity([]);
    }
  },

  renderRecentActivity(records) {
    const container = document.getElementById("dash-recent-activity");
    if (!container) return;

    if (records.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; color: var(--text-dim); padding: 2rem;">
          <p>No on-chain records registered yet.</p>
          <p style="font-size: 0.8rem; margin-top: 0.4rem;">Embed a message and register its fingerprint to create the first record.</p>
        </div>
      `;
      return;
    }

    const recent = records.slice(-5).reverse();
    container.innerHTML = recent.map((r) => `
      <div style="background: var(--bg-tertiary); padding: 0.85rem 1rem; border-radius: var(--radius-sm); margin-bottom: 0.75rem; border: 1px solid var(--border-subtle); display: flex; align-items: center; justify-content: space-between;">
        <div>
          <div style="font-family: var(--font-mono); font-size: 0.82rem; color: #38bdf8;">${r.record_id.slice(0, 18)}...</div>
          <div style="font-size: 0.75rem; color: var(--text-dim); margin-top: 2px;">Sender: ${r.sender.slice(0, 14)}... • Block Time: ${new Date(r.timestamp * 1000).toLocaleString()}</div>
        </div>
        <span class="badge badge-success">Registered</span>
      </div>
    `).join("");
  },

  handleVerifyFileSelected(file) {
    this.currentVerifyFile = file;
    document.getElementById("verify-filename").textContent = file.name;

    const reader = new FileReader();
    reader.onload = (e) => {
      document.getElementById("verify-preview-img").src = e.target.result;
      document.getElementById("verify-preview-box").style.display = "flex";
    };
    reader.readAsDataURL(file);

    // Compute hash in background immediately
    API.computeHash(file).then((res) => {
      document.getElementById("verify-computed-hash-quick").textContent = res.sha256_hash;
    }).catch(() => {});
  },

  async handleVerifySubmit() {
    if (!this.currentVerifyFile) {
      App.toast("Please select an image file to verify.", "warning");
      return;
    }

    const recordIdInput = document.getElementById("verify-record-id").value.trim();
    const btn = document.getElementById("btn-verify-action");
    btn.disabled = true;
    btn.textContent = "Verifying...";

    const resultCard = document.getElementById("verify-result-card");
    resultCard.style.display = "none";

    try {
      const res = await API.verifyImage(this.currentVerifyFile, recordIdInput);
      resultCard.style.display = "block";
      resultCard.scrollIntoView({ behavior: "smooth" });

      const badge = document.getElementById("verify-status-badge");
      const title = document.getElementById("verify-status-title");
      const desc = document.getElementById("verify-status-desc");

      document.getElementById("verify-actual-hash").textContent = res.actual_hash;
      document.getElementById("verify-expected-hash").textContent = res.expected_hash || "N/A (Not on-chain)";

      if (res.status === "MATCH") {
        badge.className = "badge badge-success";
        badge.textContent = "MATCH";
        title.textContent = "Cryptographic Integrity Confirmed";
        title.style.color = "var(--status-success)";
        desc.textContent = res.description;
      } else if (res.status === "MISMATCH") {
        badge.className = "badge badge-danger";
        badge.textContent = "MISMATCH";
        title.textContent = "Tampering Detected";
        title.style.color = "var(--status-danger)";
        desc.textContent = res.description;
      } else if (res.status === "NOT_REGISTERED") {
        badge.className = "badge badge-warning";
        badge.textContent = "NOT REGISTERED";
        title.textContent = "No On-Chain Record Found";
        title.style.color = "var(--status-warning)";
        desc.textContent = res.description;
      } else {
        badge.className = "badge badge-neutral";
        badge.textContent = "OFFLINE";
        title.textContent = "Verification Unavailable";
        title.style.color = "var(--text-muted)";
        desc.textContent = res.description;
      }

      // Record metadata if present
      const metaBox = document.getElementById("verify-record-details");
      if (res.record) {
        metaBox.style.display = "block";
        document.getElementById("verify-record-sender").textContent = res.record.sender;
        document.getElementById("verify-record-time").textContent = new Date(res.record.timestamp * 1000).toLocaleString();
      } else {
        metaBox.style.display = "none";
      }

      App.toast(`Verification complete: ${res.status}`, res.status === "MATCH" ? "success" : "warning");
    } catch (err) {
      App.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
      btn.textContent = "Verify Image Integrity";
    }
  },

  async loadExplorerRecords() {
    const list = document.getElementById("explorer-records-list");
    list.innerHTML = `<div style="text-align: center; padding: 2rem; color: var(--text-dim);">Loading on-chain records from contract...</div>`;

    try {
      const res = await API.getBlockchainRecords();
      this.explorerRecords = res.records || [];
      this.renderExplorerList(this.explorerRecords);
    } catch (err) {
      list.innerHTML = `<div style="text-align: center; padding: 2rem; color: var(--status-danger);">Failed to load records: ${err.message}</div>`;
    }
  },

  renderExplorerList(records) {
    const list = document.getElementById("explorer-records-list");
    if (records.length === 0) {
      list.innerHTML = `<div style="text-align: center; padding: 2rem; color: var(--text-dim);">No registered records found on this network.</div>`;
      return;
    }

    list.innerHTML = records.map((r) => `
      <div style="background: var(--bg-card); border: 1px solid var(--border-subtle); border-radius: var(--radius-md); padding: 1.25rem; margin-bottom: 1rem;">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.75rem;">
          <div style="display: flex; align-items: center; gap: 0.5rem;">
            <span class="badge badge-success">On-Chain Record #${r.index !== undefined ? r.index : ""}</span>
          </div>
          <span style="font-size: 0.78rem; color: var(--text-dim);">${new Date(r.timestamp * 1000).toLocaleString()}</span>
        </div>
        <div style="margin-bottom: 0.5rem;">
          <span style="font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase;">Record Identifier:</span>
          <div class="hash-pill">${r.record_id}</div>
        </div>
        <div style="margin-bottom: 0.5rem;">
          <span style="font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase;">Registered SHA-256 Hash:</span>
          <div class="hash-pill" style="color: var(--accent-cyan);">${r.image_hash}</div>
        </div>
        <div>
          <span style="font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase;">Registered By Wallet:</span>
          <div style="font-family: var(--font-mono); font-size: 0.8rem; color: var(--text-main);">${r.sender}</div>
        </div>
      </div>
    `).join("");
  },

  filterExplorerRecords(query) {
    if (!this.explorerRecords) return;
    const q = query.trim().toLowerCase();
    if (!q) {
      this.renderExplorerList(this.explorerRecords);
      return;
    }
    const filtered = this.explorerRecords.filter((r) =>
      r.record_id.toLowerCase().includes(q) ||
      r.image_hash.toLowerCase().includes(q) ||
      r.sender.toLowerCase().includes(q)
    );
    this.renderExplorerList(filtered);
  }
};

window.BlockchainUI = BlockchainUI;
