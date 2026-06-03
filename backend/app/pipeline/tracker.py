import numpy as np
from typing import Dict, List, Optional
from app.logger import logger

class ColorProfile:
    """
    Stores average visual features of a tracked person's upper body.
    """
    def __init__(self, hsv_color: np.ndarray):
        self.hsv_mean = hsv_color  # 1D array of size 3: [H, S, V]

    def distance_to(self, other: 'ColorProfile') -> float:
        # Calculate Hue-weighted Euclidean distance
        # Hue is circular (0-180 in OpenCV), so we calculate shortest angular distance
        h_diff = abs(self.hsv_mean[0] - other.hsv_mean[0])
        h_diff = min(h_diff, 180 - h_diff)
        
        # Normalize diffs to 0-1 scale
        h_norm = h_diff / 90.0
        s_norm = abs(self.hsv_mean[1] - other.hsv_mean[1]) / 255.0
        v_norm = abs(self.hsv_mean[2] - other.hsv_mean[2]) / 255.0
        
        # Return weighted distance
        return float(np.sqrt(0.5 * (h_norm ** 2) + 0.3 * (s_norm ** 2) + 0.2 * (v_norm ** 2)))

class TrackNode:
    """
    Represents a track segment from a specific camera.
    """
    def __init__(self, camera_id: str, track_id: int, start_time: float, end_time: float, color_profile: Optional[ColorProfile]):
        self.camera_id = camera_id
        self.track_id = track_id
        self.start_time = start_time
        self.end_time = end_time
        self.color_profile = color_profile

class CrossCameraTracker:
    """
    Associates track segments across multiple cameras to form global visitor sessions.
    Uses temporal transition windows and upper body shirt color similarity.
    """
    def __init__(self):
        # List of all completed track nodes
        self.nodes: List[TrackNode] = []
        # Maps camera_id -> track_id -> global_visitor_id
        self.association_map: Dict[str, Dict[int, str]] = {}
        # Counter for global visitor IDs
        self.visitor_counter = 0

    def register_track(self, camera_id: str, track_id: int, start_time: float, end_time: float, mean_hsv: Optional[np.ndarray]):
        """
        Registers a camera-specific track with its time range and visual color features.
        Attempts to associate it with an existing global session, or creates a new one.
        """
        color_profile = ColorProfile(mean_hsv) if mean_hsv is not None else None
        new_node = TrackNode(camera_id, track_id, start_time, end_time, color_profile)
        self.nodes.append(new_node)

        # Initialize internal maps
        if camera_id not in self.association_map:
            self.association_map[camera_id] = {}

        # If already associated, just return
        if track_id in self.association_map[camera_id]:
            return self.association_map[camera_id][track_id]

        best_match_visitor_id: Optional[str] = None
        best_match_score = 1.0  # Lower is better (distance metric)
        
        # Check transition and visual similarity against existing associated tracks
        for node in self.nodes[:-1]:  # Exclude the newly added node
            prev_visitor_id = self.association_map.get(node.camera_id, {}).get(node.track_id)
            if not prev_visitor_id:
                continue
                
            # Heuristic 1: Prevent associating tracks from the SAME camera (cannot be the same person at different times overlapping, unless same track split)
            if node.camera_id == camera_id:
                # If there's a big gap, maybe, but within a video, ByteTrack IDs should be distinct.
                # If track ID is the same, it's already mapped. If different, we assume different.
                continue

            # Heuristic 2: Temporal transition proximity
            # People take some time to move from one camera to another (e.g. CAM3 outside to CAM1/2 entrance)
            time_gap = abs(start_time - node.end_time)
            
            # Transition rules:
            # - CAM3 (Outside) and CAM1/CAM2 (Entrances): close in time (max 45 seconds gap)
            # - CAM1/CAM2 (Entrances) and CAM4 (Store Room) or CAM5 (Cash Counter)
            is_valid_transition = False
            if (node.camera_id == "CAM3" and camera_id in ["CAM1", "CAM2"]) or (camera_id == "CAM3" and node.camera_id in ["CAM1", "CAM2"]):
                is_valid_transition = time_gap < 45.0
            elif (node.camera_id in ["CAM1", "CAM2"] and camera_id in ["CAM4", "CAM5"]) or (camera_id in ["CAM1", "CAM2"] and node.camera_id in ["CAM4", "CAM5"]):
                is_valid_transition = time_gap < 90.0
            elif (node.camera_id == "CAM4" and camera_id == "CAM5") or (camera_id == "CAM4" and node.camera_id == "CAM5"):
                is_valid_transition = time_gap < 90.0
            
            # Allow general spatial-temporal transition if gap is small and they don't overlap in time
            # (a person cannot be in two cameras at the exact same time unless they are visible in adjacent camera overlaps CAM1/CAM2)
            is_overlapping = not (end_time < node.start_time or start_time > node.end_time)
            
            # Special case for adjacent cameras (CAM1 and CAM2 are left/right of entrance, overlapping field of views)
            if (node.camera_id in ["CAM1", "CAM2"] and camera_id in ["CAM1", "CAM2"]):
                # If they overlap in time or have very small gap, they might be the same
                if is_overlapping or time_gap < 10.0:
                    is_valid_transition = True

            # If they overlap in time in non-overlapping cameras, they CANNOT be the same person
            if is_overlapping and not (node.camera_id in ["CAM1", "CAM2"] and camera_id in ["CAM1", "CAM2"]):
                continue

            if is_valid_transition or time_gap < 30.0:
                # Compare shirt color profiles if both have one
                if color_profile and node.color_profile:
                    dist = color_profile.distance_to(node.color_profile)
                    logger.debug(f"Color dist between {node.camera_id}:{node.track_id} and {camera_id}:{track_id} is {dist:.3f}")
                    # If they are visually similar (threshold < 0.25)
                    if dist < 0.25 and dist < best_match_score:
                        best_match_score = dist
                        best_match_visitor_id = prev_visitor_id
                else:
                    # Fallback to temporal-only if color features are missing
                    # Rank by smallest time gap
                    score = time_gap / 120.0  # scale to 0-1 range
                    if score < best_match_score:
                        best_match_score = score
                        best_match_visitor_id = prev_visitor_id

        # If we found a good match, associate it
        if best_match_visitor_id and (best_match_score < 0.25 or (best_match_score < 0.5 and not color_profile)):
            self.association_map[camera_id][track_id] = best_match_visitor_id
            logger.info(
                f"Associated track {camera_id}:{track_id} with existing visitor {best_match_visitor_id} (score: {best_match_score:.3f})"
            )
        else:
            # Create a new global visitor ID
            self.visitor_counter += 1
            global_id = f"visitor_{self.visitor_counter}"
            self.association_map[camera_id][track_id] = global_id
            logger.info(
                f"Created new global visitor {global_id} for track {camera_id}:{track_id} (no matches found, best score: {best_match_score:.3f})"
            )

        return self.association_map[camera_id][track_id]

    def get_global_id(self, camera_id: str, track_id: int) -> str:
        """
        Gets the global visitor ID for a camera track.
        Creates one if it doesn't exist yet.
        """
        if camera_id in self.association_map and track_id in self.association_map[camera_id]:
            return self.association_map[camera_id][track_id]
        
        # Fallback registration with default parameters
        return self.register_track(camera_id, track_id, 0.0, 0.0, None)

    def clear(self):
        self.nodes.clear()
        self.association_map.clear()
        self.visitor_counter = 0

# Global tracker association helper
cross_camera_tracker = CrossCameraTracker()
