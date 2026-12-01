import numpy as np

def normalize_content(scores: np.ndarray) -> np.ndarray:
    """Content‑based scores are cosine similarities already in [0, 1].
    This function exists for symmetry and future extensions.
    """
    # Ensure within bounds and return as float32 for efficiency
    return np.clip(scores, 0.0, 1.0).astype(np.float32)

def normalize_collaborative(scores: np.ndarray) -> np.ndarray:
    """Collaborative predictions may be on the rating scale (e.g., 0‑5).
    Clip to the valid rating range and normalize to [0, 1].
    """
    if scores is None:
        # Caller may pass None for missing predictions
        return np.zeros(0, dtype=np.float32)
    # Clip to rating bounds (assuming 0‑5 scale)
    clipped = np.clip(scores, 0.0, 5.0)
    # Normalize to [0, 1]
    return (clipped / 5.0).astype(np.float32)
