"""Statistical Steganalysis Module.

Implements the classic Westfeld & Pfitzmann Chi-Square (χ²) Pairs of Values (PoVs) test
to estimate the probability that an image contains LSB-embedded steganographic data.
"""

from typing import Union
from PIL import Image
import numpy as np

from backend.services.steganography import _load_and_normalize_image


def analyze_steganography(image_input: Union[str, bytes, Image.Image]) -> dict:
    """Perform statistical Chi-square PoV steganalysis on an image.
    
    In natural, unmodified images, adjacent pixel values (2k and 2k+1) typically have
    independent frequencies based on scene content. Sequential LSB substitution equalizes
    the distribution of (2k, 2k+1) pairs.
    
    Returns:
        Dictionary containing detection confidence, chi-square score, and academic interpretation.
    """
    img = _load_and_normalize_image(image_input)
    arr = np.array(img.convert("RGB"), dtype=np.int32)
    
    # Flatten RGB channels
    flat = arr.flatten()
    
    # Calculate histogram of byte values [0..255]
    hist, _ = np.histogram(flat, bins=256, range=(0, 256))
    
    # Pairs of Values (PoVs): pair (2k, 2k+1) for k in [0..127]
    chi_square_sum = 0.0
    degrees_of_freedom = 0
    
    for k in range(128):
        h_even = hist[2 * k]
        h_odd = hist[2 * k + 1]
        expected = (h_even + h_odd) / 2.0
        
        # Only evaluate bins with sufficient frequency to prevent division by zero / skew
        if expected > 5:
            chi_square_sum += ((h_even - expected) ** 2) / expected
            chi_square_sum += ((h_odd - expected) ** 2) / expected
            degrees_of_freedom += 1

    # Probability estimation:
    # A low chi-square relative to degrees of freedom indicates that even/odd pairs are unnaturally equalized (stego signature)
    # A high chi-square indicates natural photographic variance
    if degrees_of_freedom > 0:
        reduced_chi_square = chi_square_sum / degrees_of_freedom
        # Normalize into a 0.0 to 1.0 likelihood scale
        # If reduced_chi_square is very small (< 1.5), strong evidence of artificial LSB leveling
        if reduced_chi_square < 1.0:
            estimated_prob = min(0.95, max(0.5, 1.0 - (reduced_chi_square / 2.0)))
        elif reduced_chi_square < 3.0:
            estimated_prob = min(0.50, max(0.2, 0.5 - ((reduced_chi_square - 1.0) * 0.15)))
        else:
            estimated_prob = max(0.02, 0.10 - (reduced_chi_square * 0.01))
    else:
        reduced_chi_square = 0.0
        estimated_prob = 0.0

    if estimated_prob > 0.65:
        verdict = "SUSPECTED_STEGO"
        description = "High likelihood of LSB modification detected based on equalized Pair of Values (PoVs) distribution."
    elif estimated_prob > 0.35:
        verdict = "INCONCLUSIVE"
        description = "Moderate variance observed. Partial payload or noisy background prevents decisive classification."
    else:
        verdict = "NATURAL_DISTRIBUTION"
        description = "Natural histogram distribution observed; no distinct global LSB equalization detected."

    return {
        "verdict": verdict,
        "estimated_probability": round(float(estimated_prob), 4),
        "confidence_percentage": round(float(estimated_prob * 100), 1),
        "chi_square_statistic": round(float(chi_square_sum), 2),
        "degrees_of_freedom": degrees_of_freedom,
        "reduced_chi_square": round(float(reduced_chi_square), 3),
        "disclaimer": (
            "Statistical steganalysis is an estimation based on the Chi-Square PoV test. "
            "It does not provide definitive mathematical proof and can be influenced by image texture or low payload rates."
        )
    }
