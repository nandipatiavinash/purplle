import cv2
import numpy as np
from app.config import settings
from app.logger import logger

def is_black_shirt(crop_img: np.ndarray) -> bool:
    """
    Analyzes the image crop of a person's upper body to determine if they are wearing a black shirt.
    Uses HSV color thresholding to detect dark/black pixels.
    """
    if crop_img is None or crop_img.size == 0:
        return False

    # Get dimensions
    h, w, _ = crop_img.shape
    
    # Focus on the upper torso: top 15% to 50% of the person's bounding box
    # to avoid the head/hair (top 15%) and pants/legs (bottom 50%)
    y_start = int(h * 0.12)
    y_end = int(h * 0.48)
    
    # Also narrow the width slightly to avoid background colors
    x_start = int(w * 0.15)
    x_end = int(w * 0.85)
    
    torso_crop = crop_img[y_start:y_end, x_start:x_end]
    if torso_crop.size == 0:
        return False

    # Convert to HSV color space for color thresholding
    hsv = cv2.cvtColor(torso_crop, cv2.COLOR_BGR2HSV)

    # Define thresholds for black/dark colors
    # In HSV:
    # - Hue (H): 0-180 (all hues can be black if saturation is very low and value is very low)
    # - Saturation (S): 0-255 (low saturation indicates gray/black/white)
    # - Value (V): 0-65 (very low brightness is black/dark grey)
    lower_black = np.array([0, 0, 0])
    upper_black = np.array([180, 255, 65])

    # Create mask for black pixels
    mask = cv2.inRange(hsv, lower_black, upper_black)
    
    # Calculate percentage of black pixels in the torso region
    black_pixels = cv2.countNonZero(mask)
    total_pixels = torso_crop.shape[0] * torso_crop.shape[1]
    
    black_ratio = black_pixels / total_pixels if total_pixels > 0 else 0.0
    
    is_staff = black_ratio >= settings.STAFF_BLACK_THRESHOLD
    
    logger.debug(
        f"Staff Classification - Ratio: {black_ratio:.2f}, Threshold: {settings.STAFF_BLACK_THRESHOLD}, Is Staff: {is_staff}"
    )
    
    return is_staff

class TrackClassifier:
    """
    Thread-safe tracker classification manager. It accumulates frame-by-frame 
    shirt classification predictions for each track ID and performs a majority vote.
    """
    def __init__(self):
        # Maps camera_id -> track_id -> list of booleans (True for staff, False for customer)
        self.predictions = {}

    def add_prediction(self, camera_id: str, track_id: int, is_staff: bool):
        if camera_id not in self.predictions:
            self.predictions[camera_id] = {}
        if track_id not in self.predictions[camera_id]:
            self.predictions[camera_id][track_id] = []
        self.predictions[camera_id][track_id].append(is_staff)

    def get_classification(self, camera_id: str, track_id: int) -> str:
        """
        Gets the final classification based on majority vote of predictions.
        Returns "staff" or "customer".
        """
        if (camera_id not in self.predictions or 
            track_id not in self.predictions[camera_id] or 
            not self.predictions[camera_id][track_id]):
            return "customer"  # Default fallback

        preds = self.predictions[camera_id][track_id]
        staff_votes = sum(1 for p in preds if p)
        staff_ratio = staff_votes / len(preds)
        
        # If >50% of the frames indicate black shirt, classify as staff
        label = "staff" if staff_ratio >= 0.50 else "customer"
        logger.info(
            f"Voted track classification - Cam: {camera_id}, Track: {track_id}, Staff Ratio: {staff_ratio:.2%}, Final: {label}"
        )
        return label

    def clear(self):
        self.predictions.clear()

# Global track classifier helper
track_classifier = TrackClassifier()
