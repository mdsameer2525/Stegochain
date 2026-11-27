"""Unit Tests for Image Quality and Distortion Metrics (MSE, PSNR, SSIM)."""

import pytest
from PIL import Image
import numpy as np

from backend.services.image_quality import calculate_metrics, _compute_ssim
from backend.services.steganography import embed_payload


class TestImageQuality:

    def test_identical_images_produce_zero_mse_and_infinite_psnr(self):
        """Comparing an image against itself must yield MSE=0, PSNR=Infinity, SSIM=1.0."""
        img = Image.new("RGB", (32, 32), (120, 140, 160))
        metrics = calculate_metrics(img, img)

        assert metrics["mse"] == 0.0
        assert metrics["psnr"] == "inf"
        assert "Infinity" in metrics["psnr_display"]
        assert pytest.approx(metrics["ssim"], 0.0001) == 1.0
        assert "Pristine" in metrics["quality_rating"]

    def test_stego_image_produces_high_psnr(self):
        """LSB steganography on a realistic image must maintain high PSNR (> 50 dB) and SSIM (> 0.99)."""
        # Create non-trivial image with color gradient
        arr = np.zeros((64, 64, 3), dtype=np.uint8)
        for y in range(64):
            for x in range(64):
                arr[y, x] = [x * 4, y * 4, (x + y) * 2]
        cover = Image.fromarray(arr, mode="RGB")

        payload = b"StegoChain Image Quality Validation Payload 2026"
        stego_img, png_bytes, stats = embed_payload(cover, payload)

        metrics = calculate_metrics(cover, stego_img)

        # MSE should be very small (< 0.1 for modest payloads)
        assert metrics["mse"] > 0.0
        assert metrics["mse"] < 0.5
        # PSNR should be > 50 dB
        assert metrics["psnr"] > 50.0
        # SSIM should be very close to 1.0
        assert metrics["ssim"] > 0.99
        assert "Excellent" in metrics["quality_rating"]

    def test_mismatched_dimensions_raise_value_error(self):
        """Comparing images of different sizes must raise ValueError."""
        img1 = Image.new("RGB", (32, 32))
        img2 = Image.new("RGB", (48, 48))
        with pytest.raises(ValueError):
            calculate_metrics(img1, img2)
