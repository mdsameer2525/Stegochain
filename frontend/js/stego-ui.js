/**
 * Steganography UI Module.
 * Manages embedding, extraction, capacity calculations, and image previews.
 */

const StegoUI = {
  currentCoverFile: null,
  currentStegoExtractFile: null,
  lastEmbedResult: null,

  init() {
    this.bindEvents();
  },

  bindEvents() {
    // 1. Cover Image Dropzone
    const coverDropzone = document.getElementById("cover-dropzone");
    const coverInput = document.getElementById("cover-input");
    if (coverDropzone && coverInput) {
      this.setupDropzone(coverDropzone, coverInput, (file) => this.handleCoverSelected(file));
    }

    // 2. Secret Message input for live capacity gauge
    const messageInput = document.getElementById("embed-message");
    if (messageInput) {
      messageInput.addEventListener("input", () => this.updateCapacityGauge());
    }

    // 3. Embed Passphrase strength check
    const embedPass = document.getElementById("embed-passphrase");
    if (embedPass) {
      embedPass.addEventListener("input", (e) => this.updatePasswordStrength(e.target.value));
    }

    // 4. Show/Hide passphrase buttons
    document.querySelectorAll(".btn-toggle-pass").forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetId = btn.getAttribute("data-target");
        const input = document.getElementById(targetId);
        if (input) {
          input.type = input.type === "password" ? "text" : "password";
        }
      });
    });

    // 5. Embed Submit Button
    const btnEmbed = document.getElementById("btn-embed-action");
    if (btnEmbed) {
      btnEmbed.addEventListener("click", () => this.handleEmbedSubmit());
    }

    // 6. Stego Extract Dropzone
    const extractDropzone = document.getElementById("extract-dropzone");
    const extractInput = document.getElementById("extract-input");
    if (extractDropzone && extractInput) {
      this.setupDropzone(extractDropzone, extractInput, (file) => this.handleExtractFileSelected(file));
    }

    // 7. Extract Submit Button
    const btnExtract = document.getElementById("btn-extract-action");
    if (btnExtract) {
      btnExtract.addEventListener("click", () => this.handleExtractSubmit());
    }

    // 8. Register on Blockchain button from embed results
    const btnRegisterEmbed = document.getElementById("btn-register-embed-result");
    if (btnRegisterEmbed) {
      btnRegisterEmbed.addEventListener("click", () => this.handleRegisterFromEmbed());
    }
  },

  setupDropzone(dropzone, input, onFileSelected) {
    ["dragenter", "dragover"].forEach((event) => {
      dropzone.addEventListener(event, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      });
    });

    ["dragleave", "drop"].forEach((event) => {
      dropzone.addEventListener(event, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
      });
    });

    dropzone.addEventListener("drop", (e) => {
      if (e.dataTransfer.files.length > 0) {
        input.files = e.dataTransfer.files;
        onFileSelected(e.dataTransfer.files[0]);
      }
    });

    input.addEventListener("change", (e) => {
      if (e.target.files.length > 0) {
        onFileSelected(e.target.files[0]);
      }
    });
  },

  async handleCoverSelected(file) {
    if (!file.type.includes("png") && !file.name.toLowerCase().endsWith(".png")) {
      App.toast("Please select a lossless PNG image.", "warning");
    }

    this.currentCoverFile = file;
    document.getElementById("cover-filename").textContent = file.name;
    document.getElementById("cover-filesize").textContent = `(${(file.size / 1024).toFixed(1)} KB)`;

    // Preview
    const reader = new FileReader();
    reader.onload = (e) => {
      const previewImg = document.getElementById("cover-preview-img");
      previewImg.src = e.target.result;
      document.getElementById("cover-preview-box").style.display = "flex";
    };
    reader.readAsDataURL(file);

    // Live capacity inquiry
    try {
      const res = await API.getCapacity(file);
      const cap = res.capacity;
      document.getElementById("capacity-dimensions").textContent = `${cap.width} × ${cap.height} px`;
      document.getElementById("capacity-max-bytes").textContent = `${cap.max_payload_bytes.toLocaleString()} bytes`;
      this.maxPayloadBytes = cap.max_payload_bytes;
      this.updateCapacityGauge();
    } catch (err) {
      App.toast(err.message, "danger");
    }
  },

  updateCapacityGauge() {
    const msg = document.getElementById("embed-message").value || "";
    const msgBytes = new TextEncoder().encode(msg).length;
    // Add encryption metadata overhead (~45 bytes: 1B ver + 16B salt + 12B nonce + 16B tag)
    const estimatedTotal = msgBytes > 0 ? msgBytes + 45 : 0;

    document.getElementById("payload-size-label").textContent = `${estimatedTotal} bytes`;

    if (this.maxPayloadBytes && this.maxPayloadBytes > 0) {
      const pct = Math.min(100, Math.round((estimatedTotal / this.maxPayloadBytes) * 100));
      const fill = document.getElementById("capacity-progress-fill");
      fill.style.width = `${pct}%`;
      if (pct > 90) {
        fill.style.background = "var(--status-danger)";
      } else if (pct > 60) {
        fill.style.background = "var(--status-warning)";
      } else {
        fill.style.background = "linear-gradient(90deg, var(--accent-cyan), var(--accent-indigo))";
      }
    }
  },

  updatePasswordStrength(pass) {
    const indicator = document.getElementById("pass-strength-label");
    if (!pass) {
      indicator.textContent = "";
      return;
    }
    let score = 0;
    if (pass.length >= 8) score++;
    if (pass.length >= 12) score++;
    if (/[A-Z]/.test(pass) && /[a-z]/.test(pass)) score++;
    if (/[0-9]/.test(pass)) score++;
    if (/[^A-Za-z0-9]/.test(pass)) score++;

    if (score <= 2) {
      indicator.textContent = "Strength: Weak (easy to guess)";
      indicator.style.color = "var(--status-danger)";
    } else if (score <= 4) {
      indicator.textContent = "Strength: Moderate (standard)";
      indicator.style.color = "var(--status-warning)";
    } else {
      indicator.textContent = "Strength: Strong (high entropy)";
      indicator.style.color = "var(--status-success)";
    }
  },

  async handleEmbedSubmit() {
    if (!this.currentCoverFile) {
      App.toast("Please select a cover image first.", "warning");
      return;
    }
    const message = document.getElementById("embed-message").value;
    const passphrase = document.getElementById("embed-passphrase").value;
    const title = document.getElementById("embed-title").value;

    if (!message.trim()) {
      App.toast("Please enter a secret message.", "warning");
      return;
    }
    if (!passphrase) {
      App.toast("Please specify an encryption passphrase.", "warning");
      return;
    }

    const btn = document.getElementById("btn-embed-action");
    btn.disabled = true;
    btn.innerHTML = `<span>Encrypting & Embedding...</span>`;

    try {
      const res = await API.embedMessage(this.currentCoverFile, message, passphrase, title);
      this.lastEmbedResult = res;

      // Show results section
      document.getElementById("embed-results-card").style.display = "block";
      document.getElementById("embed-results-card").scrollIntoView({ behavior: "smooth" });

      // Output preview
      document.getElementById("stego-preview-img").src = res.stego_image_data_uri;
      document.getElementById("stego-download-btn").href = res.download_url;

      // Hashes & Metrics
      document.getElementById("embed-result-hash").textContent = res.sha256_hash;
      document.getElementById("embed-result-record-id").textContent = res.record_id;
      document.getElementById("embed-metric-psnr").textContent = res.metrics.psnr_display;
      document.getElementById("embed-metric-mse").textContent = res.metrics.mse;
      document.getElementById("embed-metric-ssim").textContent = res.metrics.ssim;
      document.getElementById("embed-metric-rating").textContent = res.metrics.quality_rating;
      document.getElementById("embed-steganalysis-verdict").textContent = `${res.steganalysis.verdict} (${res.steganalysis.confidence_percentage}% confidence)`;

      App.toast("Message encrypted and embedded successfully!", "success");
    } catch (err) {
      App.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
      btn.innerHTML = `<span>Encrypt & Embed Message</span>`;
    }
  },

  async handleRegisterFromEmbed() {
    if (!this.lastEmbedResult) return;

    const btn = document.getElementById("btn-register-embed-result");
    btn.disabled = true;
    btn.textContent = "Submitting Transaction...";

    try {
      const res = await API.registerOnBlockchain(
        this.lastEmbedResult.record_id,
        this.lastEmbedResult.sha256_hash
      );

      const receipt = res.receipt;
      document.getElementById("embed-blockchain-receipt").style.display = "block";
      document.getElementById("embed-receipt-tx").textContent = receipt.transaction_hash;
      document.getElementById("embed-receipt-block").textContent = receipt.block_number;
      btn.style.display = "none";

      App.toast("Fingerprint registered on blockchain!", "success");
      BlockchainUI.refreshDashboard();
    } catch (err) {
      App.toast(`Registration failed: ${err.message}`, "danger");
      btn.disabled = false;
      btn.textContent = "Retry Blockchain Registration";
    }
  },

  handleExtractFileSelected(file) {
    this.currentStegoExtractFile = file;
    document.getElementById("extract-filename").textContent = file.name;

    const reader = new FileReader();
    reader.onload = (e) => {
      document.getElementById("extract-preview-img").src = e.target.result;
      document.getElementById("extract-preview-box").style.display = "flex";
    };
    reader.readAsDataURL(file);
  },

  async handleExtractSubmit() {
    if (!this.currentStegoExtractFile) {
      App.toast("Please select a stego-image.", "warning");
      return;
    }
    const pass = document.getElementById("extract-passphrase").value;
    if (!pass) {
      App.toast("Please enter the decryption passphrase.", "warning");
      return;
    }

    const btn = document.getElementById("btn-extract-action");
    btn.disabled = true;
    btn.textContent = "Decrypting...";

    const resultBox = document.getElementById("extract-result-box");
    const errorBox = document.getElementById("extract-error-box");
    resultBox.style.display = "none";
    errorBox.style.display = "none";

    try {
      const res = await API.extractMessage(this.currentStegoExtractFile, pass);
      resultBox.style.display = "block";
      document.getElementById("extracted-message-text").value = res.message;
      document.getElementById("extracted-image-hash").textContent = res.image_hash;

      const chainBadge = document.getElementById("extracted-blockchain-badge");
      if (res.is_registered) {
        chainBadge.className = "badge badge-success";
        chainBadge.textContent = "Verified on Blockchain";
      } else {
        chainBadge.className = "badge badge-warning";
        chainBadge.textContent = "Unregistered on Blockchain";
      }

      App.toast("Message decrypted successfully!", "success");
    } catch (err) {
      errorBox.style.display = "block";
      document.getElementById("extract-error-text").textContent = err.message;
      App.toast("Extraction / Decryption failed.", "danger");
    } finally {
      btn.disabled = false;
      btn.textContent = "Extract & Authenticate Message";
    }
  }
};

window.StegoUI = StegoUI;
