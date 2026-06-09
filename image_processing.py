# image_processing.py

""" Steps: grayscale → denoise → contrast boost → deskew → binarise"""

import cv2
import numpy as np


def load_and_preprocess(image_path: str) -> np.ndarray:

    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    gray = _to_grayscale(img)
    denoised = _denoise(gray)
    contrasted = _boost_contrast(denoised)
    deskewed = _deskew(contrasted)
    binary = _binarise(deskewed)

    return binary




def _to_grayscale(img: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def _denoise(gray: np.ndarray) -> np.ndarray:
    
    return cv2.fastNlMeansDenoising(gray, h=10)


def _boost_contrast(gray: np.ndarray) -> np.ndarray:
    
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def _deskew(gray: np.ndarray) -> np.ndarray:
    
    coordinates = np.column_stack(np.where(gray > 0))
    if len(coordinates) == 0:
        return gray

    angle = cv2.minAreaRect(coordinates)[-1]
    angle = -(90 + angle) if angle < -45 else -angle

    
    if abs(angle) < 0.5:
        return gray

    h, w = gray.shape[:2]
    matrix = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    return cv2.warpAffine(
        gray, matrix, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def _binarise(gray: np.ndarray) -> np.ndarray:
   
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary
