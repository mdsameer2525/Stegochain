/**
 * Main Application Orchestrator for StegoChain.
 * Handles tab navigation, toast alerts, clipboard copying, and sample generation.
 */

const App = {
  activeTab: "landing",

  init() {
    this.bindNavigation();
    this.bindCopyButtons();
    this.bindSampleGenerators();

    // Initialize sub-modules
    StegoUI.init();
    BlockchainUI.init();
    if (window.NetworkMonitor) NetworkMonitor.init();

    // Check URL hash if present
    const hash = window.location.hash.replace("#", "");
    if (hash && document.getElementById(`view-${hash}`)) {
      this.switchTab(hash);
    } else {
      this.switchTab("landing");
    }
  },

  bindNavigation() {
    // Navigation bar buttons
    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetView = btn.getAttribute("data-view");
        this.switchTab(targetView);
      });
    });

    // Quick action / landing page buttons
    document.querySelectorAll("[data-action-view]").forEach((el) => {
      el.addEventListener("click", () => {
        const targetView = el.getAttribute("data-action-view");
        this.switchTab(targetView);
      });
    });

    // Brand logo returns to landing
    const brand = document.querySelector(".brand");
    if (brand) {
      brand.addEventListener("click", () => this.switchTab("landing"));
    }
  },

  switchTab(viewName) {
    if (this.activeTab === "network-monitor" && viewName !== "network-monitor" && window.NetworkMonitor) {
      NetworkMonitor.deactivate();
    }
    // Hide all view sections
    document.querySelectorAll(".view-section").forEach((sec) => {
      sec.classList.remove("active");
    });

    // Deactivate nav buttons
    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.classList.remove("active");
      if (btn.getAttribute("data-view") === viewName) {
        btn.classList.add("active");
      }
    });

    // Show target section
    const targetSection = document.getElementById(`view-${viewName}`);
    if (targetSection) {
      targetSection.classList.add("active");
      this.activeTab = viewName;
      window.location.hash = viewName;
      window.scrollTo({ top: 0, behavior: "smooth" });

      // Trigger view-specific loads
      if (viewName === "explorer") {
        BlockchainUI.loadExplorerRecords();
      } else if (viewName === "dashboard") {
        BlockchainUI.refreshDashboard();
      } else if (viewName === "network-monitor" && window.NetworkMonitor) {
        NetworkMonitor.activate();
      }
    }
  },

  bindCopyButtons() {
    document.addEventListener("click", (e) => {
      const copyBtn = e.target.closest(".btn-copy");
      if (copyBtn) {
        const targetId = copyBtn.getAttribute("data-copy-target");
        let text = "";
        if (targetId) {
          const el = document.getElementById(targetId);
          text = el ? (el.value !== undefined ? el.value : el.textContent) : "";
        } else {
          text = copyBtn.getAttribute("data-copy-text") || "";
        }
        if (text) {
          this.copyToClipboard(text);
        }
      }
    });
  },

  copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
      this.toast("Copied to clipboard!", "success");
    }).catch(() => {
      this.toast("Failed to copy to clipboard.", "danger");
    });
  },

  toast(message, type = "neutral") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = `toast`;

    let colorIcon = "ℹ️";
    if (type === "success") colorIcon = "✅";
    if (type === "warning") colorIcon = "⚠️";
    if (type === "danger") colorIcon = "❌";

    toast.innerHTML = `
      <span>${colorIcon}</span>
      <div style="flex: 1;">${message}</div>
    `;

    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateX(100%)";
      toast.style.transition = "all 0.3s ease";
      setTimeout(() => toast.remove(), 300);
    }, 4000);
  },

  bindSampleGenerators() {
    // Allows user/teacher to generate a clean PNG directly inside the browser for zero-friction testing
    const btnSampleCover = document.getElementById("btn-generate-sample-cover");
    if (btnSampleCover) {
      btnSampleCover.addEventListener("click", () => {
        const canvas = document.createElement("canvas");
        canvas.width = 400;
        canvas.height = 300;
        const ctx = canvas.getContext("2d");

        // Create gradient pattern
        const grad = ctx.createLinearGradient(0, 0, 400, 300);
        grad.addColorStop(0, "#0f172a");
        grad.addColorStop(0.5, "#1e293b");
        grad.addColorStop(1, "#0369a1");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, 400, 300);

        // Cyber grid lines
        ctx.strokeStyle = "rgba(56, 189, 248, 0.15)";
        ctx.lineWidth = 1;
        for (let x = 0; x < 400; x += 20) {
          ctx.beginPath();
          ctx.moveTo(x, 0);
          ctx.lineTo(x, 300);
          ctx.stroke();
        }
        for (let y = 0; y < 300; y += 20) {
          ctx.beginPath();
          ctx.moveTo(0, y);
          ctx.lineTo(400, y);
          ctx.stroke();
        }

        // Stego text badge
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 20px sans-serif";
        ctx.fillText("StegoChain Cover Image", 40, 140);
        ctx.fillStyle = "#94a3b8";
        ctx.font = "14px monospace";
        ctx.fillText("Resolution: 400x300 | 24-bit Lossless PNG", 40, 170);

        canvas.toBlob((blob) => {
          const file = new File([blob], "stegochain_sample_cover.png", { type: "image/png" });
          StegoUI.handleCoverSelected(file);
          this.toast("Sample cover image generated and selected!", "success");
        }, "image/png");
      });
    }
  }
};

document.addEventListener("DOMContentLoaded", () => {
  App.init();
});

window.App = App;
