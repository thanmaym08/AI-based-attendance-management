"""Image decoding, EXIF orientation preservation, and CLAHE lighting normalization."""

import io
from typing import Tuple
import cv2
import numpy as np
from PIL import Image, ImageOps


def decode_image_with_exif(image_bytes: bytes) -> np.ndarray:
    """
    Decode raw image bytes into a BGR numpy array while preserving
    original camera pixels and applying EXIF orientation losslessly.
    """
    if not image_bytes:
        raise ValueError("Empty image payload")

    try:
        pil_img = Image.open(io.BytesIO(image_bytes))
        pil_img = ImageOps.exif_transpose(pil_img)
        if pil_img.mode != "RGB":
            pil_img = pil_img.convert("RGB")
        rgb = np.array(pil_img)
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    except Exception as exc:
        # Fallback to OpenCV decode if Pillow cannot parse EXIF
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f"Unable to decode image: {exc}") from exc
        return bgr


def apply_clahe(
    bgr: np.ndarray,
    clip_limit: float = 2.0,
    tile_grid_size: Tuple[int, int] = (8, 8),
) -> np.ndarray:
    """
    Normalize uneven classroom lighting (window glare / projector dimness)
    using CLAHE on the L channel in LAB color space.
    """
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tuple(tile_grid_size))
    l_eq = clahe.apply(l_chan)
    merged = cv2.merge((l_eq, a_chan, b_chan))
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
