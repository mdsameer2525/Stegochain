/**
 * StegoChain API Client.
 * Interfaces with Flask backend endpoints.
 */

const API = {
  baseUrl: window.location.origin,

  async checkHealth() {
    const res = await fetch(`${this.baseUrl}/api/health`);
    return res.json();
  },

  async getCapacity(file) {
    const formData = new FormData();
    formData.append("image", file);
    const res = await fetch(`${this.baseUrl}/api/stego/capacity`, {
      method: "POST",
      body: formData
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Failed to calculate capacity.");
    }
    return res.json();
  },

  async embedMessage(coverFile, message, passphrase, title) {
    const formData = new FormData();
    formData.append("cover_image", coverFile);
    formData.append("message", message);
    formData.append("passphrase", passphrase);
    formData.append("title", title || "Stego-Image");

    const res = await fetch(`${this.baseUrl}/api/stego/embed`, {
      method: "POST",
      body: formData
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Embedding failed.");
    }
    return res.json();
  },

  async extractMessage(stegoFile, passphrase) {
    const formData = new FormData();
    formData.append("stego_image", stegoFile);
    formData.append("passphrase", passphrase);

    const res = await fetch(`${this.baseUrl}/api/stego/extract`, {
      method: "POST",
      body: formData
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Extraction failed.");
    }
    return res.json();
  },

  async computeHash(imageFile) {
    const formData = new FormData();
    formData.append("image", imageFile);
    const res = await fetch(`${this.baseUrl}/api/image/hash`, {
      method: "POST",
      body: formData
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Hash computation failed.");
    }
    return res.json();
  },

  async verifyImage(imageFile, recordId) {
    const formData = new FormData();
    formData.append("image", imageFile);
    if (recordId) {
      formData.append("record_id", recordId);
    }

    const res = await fetch(`${this.baseUrl}/api/image/verify`, {
      method: "POST",
      body: formData
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Verification request failed.");
    }
    return res.json();
  },

  async getBlockchainStatus() {
    const res = await fetch(`${this.baseUrl}/api/blockchain/status`);
    return res.json();
  },

  async registerOnBlockchain(recordId, imageHash) {
    const res = await fetch(`${this.baseUrl}/api/blockchain/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ record_id: recordId, image_hash: imageHash })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Registration transaction failed.");
    }
    return res.json();
  },

  async getBlockchainRecords() {
    const res = await fetch(`${this.baseUrl}/api/blockchain/records`);
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Failed to fetch blockchain records.");
    }
    return res.json();
  }
};

window.API = API;
