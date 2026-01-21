import cv2
import torch
import numpy as np
import os
import warnings
warnings.filterwarnings("ignore")


# Load MiDaS model (choose 'MiDaS_small' for faster but less accurate)
def load_midas_model(model_type="DPT_Large"):
    midas = torch.hub.load("intel-isl/MiDaS", model_type)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    # device = "cpu"
    midas.to(device)
    midas.eval()
    
    midas_transforms = torch.hub.load("intel-isl/MiDaS", "transforms")
    if model_type in ["DPT_Large", "DPT_Hybrid"]:
        transform = midas_transforms.dpt_transform
    else:
        transform = midas_transforms.small_transform
    return midas, transform, device

# Compute depth map
def compute_depth_map(img, midas, transform, device):
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    input_batch = transform(img_rgb).to(device)
    with torch.no_grad():
        prediction = midas(input_batch)
        prediction = torch.nn.functional.interpolate(
            prediction.unsqueeze(1),
            size=img.shape[:2],
            mode="bicubic",
            align_corners=False,
        ).squeeze()
    depth_map = prediction.cpu().numpy()
    depth_map = cv2.normalize(depth_map, None, 0, 255, cv2.NORM_MINMAX)  # Normalize for visualization
    return depth_map

# Segment grooves (dark areas in grayscale image)
def segment_grooves(gray_img, threshold=100):
    _, binary = cv2.threshold(gray_img, threshold, 255, cv2.THRESH_BINARY_INV)
    kernel = np.ones((5, 5), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)  # Close small gaps
    return binary

# Calculate average depth difference between treads and grooves
def calculate_tread_depth(depth_map, groove_mask):
    # Tread areas (non-groove)
    tread_mask = cv2.bitwise_not(groove_mask)
    
    # Average depth in groove and tread regions
    groove_depths = depth_map[groove_mask > 0]
    tread_depths = depth_map[tread_mask > 0]
    
    if len(groove_depths) == 0 or len(tread_depths) == 0:
        return 0.0  # No detection
    
    avg_groove_depth = np.mean(groove_depths)
    avg_tread_depth = np.mean(tread_depths)
    
    # Relative depth difference (higher values indicate deeper grooves)
    relative_depth = abs(avg_groove_depth - avg_tread_depth)
    return relative_depth


def calculate_tread_depth(depth_map, groove_mask):
    tread_mask = cv2.bitwise_not(groove_mask)
    
    groove_depths = depth_map[groove_mask > 0]
    tread_depths = depth_map[tread_mask > 0]
    
    if len(groove_depths) < 100 or len(tread_depths) < 100:
        return None
    
    # Higher percentile = closer (tread tops), lower = deeper (grooves)
    # MiDaS usually has higher values = closer
    tread_top = np.percentile(tread_depths, 90)   # robust to outliers
    groove_bottom = np.percentile(groove_depths, 10)
    
    pixel_depth = tread_top - groove_bottom
    return pixel_depth

# New: Estimate pixels per mm (auto + fallback)
def estimate_pixels_per_mm(img_width_pixels, assumed_groove_spacing_mm=10.0):
    # Option 1: Very simple fallback using image width as proxy
    # Typical passenger car tire tread width ~180-220 mm → use ~80% as tread area
    typical_tread_width_mm = 190.0
    return img_width_pixels / typical_tread_width_mm   # rough pixels/mm

    # Better if you can measure: replace above with your manual value
    # Example: if you measure 250 pixels for a 25mm feature → return 250 / 25

# New: Tire condition categories
def get_tire_condition(depth_mm):
    if depth_mm is None:
        return "Unknown (detection failed)"
    if depth_mm >= 6.0:
        return "Green → New"
    elif depth_mm >= 4.5:
        return "Light Green → Good"
    # elif depth_mm >= 3.0:
    #     return "Yellow: 3.0 – 4.4 mm → Recommend replacement"
    # elif depth_mm >= 2.0:
    #     return "Orange: 2.0 – 2.9 mm → Recondition before sale"
    else:
        return "Need to replace "
