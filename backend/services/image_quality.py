"""Image Quality and Capacity Analysis Service.

Computes visual distortion metrics (MSE, PSNR, SSIM) between cover and stego images,
along with capacity utilization statistics.
"""

import math
from typing import Union
from PIL import Image
import numpy as np

from backend.services.steganography import _load_and_normalize_image


def calculate_metrics(
    original_input: Union[str, bytes, Image.Image],
    stego_input: Union[str, bytes, Image.Image]
) -> dict:
    """Calculate MSE, PSNR, and SSIM between original cover image and stego-image.
    
    Args:
        original_input: Original cover image.
        stego_input: Stego-image after embedding.
        
    Returns:
        Dictionary of quality and capacity metrics.
    """
    img_orig = _load_and_normalize_image(original_input)
    img_stego = _load_and_normalize_image(stego_input)

    if img_orig.size != img_stego.size:
        raise ValueError("Cannot compare images of different dimensions.")

    # Convert RGB channels to float arrays
    arr_orig = np.array(img_orig.convert("RGB"), dtype=np.float64)
    arr_stego = np.array(img_stego.convert("RGB"), dtype=np.float64)

    # 1. Mean Squared Error (MSE)
    diff = arr_orig - arr_stego
    mse = float(np.mean(diff ** 2))

    # 2. Peak Signal-to-Noise Ratio (PSNR)
    if mse == 0.0:
        psnr = float("inf")
        psnr_display = "Infinity (Identical Images)"
    else:
        psnr = 10.0 * math.log10((255.0 ** 2) / mse)
        psnr_display = f"{round(psnr, 2)} dB"

    # 3. Structural Similarity Index (SSIM)
    ssim = _compute_ssim(arr_orig, arr_stego)

    # Qualitative interpretation
    if psnr == float("inf"):
        quality_rating = "Pristine (No modifications)"
    elif psnr >= 50.0:
        quality_rating = "Excellent (Imperceptible distortion)"
    elif psnr >= 35.0:
        quality_rating = "Good (Minimal distortion)"
    else:
        quality_rating = "Degraded (Noticeable visual alteration)"

    return {
        "mse": round(mse, 6),
        "psnr": round(psnr, 2) if psnr != float("inf") else "inf",
        "psnr_display": psnr_display,
        "ssim": round(ssim, 6),
        "quality_rating": quality_rating,
        "disclaimer": (
            "Image similarity metrics measure visual distortion relative to the cover image. "
            "High PSNR (>50 dB) indicates human imperceptibility, but does not guarantee resistance to statistical steganalysis."
        )
    }


def _compute_ssim(arr1: np.ndarray, arr2: np.ndarray) -> float:
    """Compute mean Structural Similarity Index (SSIM) across RGB channels."""
    # Constants from Wang et al. (2004)
    k1, k2 = 0.01, 0.03
    l_dyn = 255.0
    c1 = (k1 * l_dyn) ** 2
    c2 = (k2 * l_dyn) ** 2

    channel_ssims = []
    # Compute SSIM per channel
    for c in range(arr1.shape[2]):
        x = arr1[..., c]
        y = arr2[..., c]

        mu_x = np.mean(x)
        mu_y = np.mean(y)

        sigma_x_sq = np.var(x)
        sigma_y_sq = np.var(y)
        sigma_xy = np.mean((x - mu_x) * (y - mu_y))

        numerator = (2 * mu_x * mu_y + c1) * (2 * sigma_xy + c2)
        denominator = (mu_x ** 2 + mu_y ** 2 + c1) * (sigma_x_sq + sigma_y_sq + c2)

        if denominator == 0:
            ssim_val = 1.0
        else:
            ssim_val = float(numerator / denominator)
        channel_ssims.append(ssim_val)

    return float(np.mean(channel_ssims))
