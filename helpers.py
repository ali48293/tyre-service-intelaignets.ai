import cv2
import torch
import numpy as np
import matplotlib.pyplot as plt
from argparse import ArgumentParser
import os
import statistics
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

# Visualize results
# def visualize(img, depth_map, groove_mask, output_path="output.png"):
#     fig, axs = plt.subplots(1, 3, figsize=(15, 5))
#     axs[0].imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
#     axs[0].set_title("Original Image")
#     axs[1].imshow(depth_map, cmap="plasma")
#     axs[1].set_title("Depth Map")
#     axs[2].imshow(groove_mask, cmap="gray")
#     axs[2].set_title("Groove Mask")
#     plt.savefig(output_path)
#     plt.show()

def visualize(img, depth_map, groove_mask, tread_depth_pixels, pixels_per_mm, depth_mm, condition, 
              output_path="output.png"):
    """
    Visualizes original image, depth map, groove mask + adds analysis results as text overlay
    """
    fig, axs = plt.subplots(1, 3, figsize=(18, 6))  # Slightly wider for better layout
    
    # Original Image
    axs[0].imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    axs[0].set_title("Original Image", fontsize=12)
    axs[0].axis('off')
    
    # Depth Map
    axs[1].imshow(depth_map, cmap="plasma")
    axs[1].set_title("Depth Map", fontsize=12)
    axs[1].axis('off')
    
    # Groove Mask
    axs[2].imshow(groove_mask, cmap="gray")
    axs[2].set_title("Groove Mask", fontsize=12)
    axs[2].axis('off')
    
    # Optional: Main title
    # fig.suptitle("Tire Tread Depth Analysis", fontsize=16, fontweight='bold', y=1.02)
    
    # Add analysis results as text overlay (bottom center)
    text_str = (
        f"Relative depth: {tread_depth_pixels:.1f} pixels\n"
        f"Pixels per mm:   {pixels_per_mm:.2f}\n"
        f"Estimated depth: {depth_mm:.1f} mm\n"
        f"Condition:       {condition}"
    )
    
    # Place text at bottom-center of the whole figure
    # Adjust x/y (0..1 coordinates), fontsize, and bbox as needed
    fig.text(
        x=0.5, y=0.02,               # bottom center
        s=text_str,
        ha='center',                 # horizontal alignment
        va='bottom',                 # vertical alignment
        fontsize=11,
        fontweight='medium',
        color='black',
        bbox=dict(
            facecolor='white',
            alpha=0.75,              # semi-transparent white background
            edgecolor='gray',
            boxstyle='round,pad=0.5'
        )
    )
    
    # Tight layout prevents overlap + save + show
    plt.tight_layout(rect=[0, 0.08, 1, 0.98])  # Leave space at bottom for text
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.show()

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

# if __name__ == "__main__":
    # parser = ArgumentParser()
    # parser.add_argument("--image", required=True, help="Path to tire image")
    # parser.add_argument("--model_type", default="DPT_Large", choices=["DPT_Large", "DPT_Hybrid", "MiDaS_small"], help="MiDaS model type")
    # parser.add_argument("--threshold", type=int, default=100, help="Intensity threshold for groove segmentation (adjust based on image lighting)")
    # args = parser.parse_args()
    # image_folder = os.listdir('Benchmark')
    # images_list = [os.path.join("Benchmark",img) for img in image_folder]

    # for idx, single_img in enumerate(images_list):
    #     args = {'image': single_img, 'model_type': 'DPT_Large', 'threshold': 100}
        
    #     # Load image
    #     img = cv2.imread(args['image'])
    #     if img is None:
    #         raise ValueError("Image not found!")
        
    #     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
    #     # Load model and compute depth
    #     midas, transform, device = load_midas_model(args['model_type'])
    #     depth_map = compute_depth_map(img, midas, transform, device)
        
    #     # Segment grooves
    #     groove_mask = segment_grooves(gray, args['threshold'])
        
    #     # Calculate relative depth in pixels
    #     tread_depth_pixels = calculate_tread_depth(depth_map, groove_mask)
        
    #     if tread_depth_pixels is None:
    #         print(f"Image {single_img}: Detection failed - insufficient groove/tread areas")
    #         continue
        
    #     # Estimate scale
    #     img_height, img_width = img.shape[:2]
    #     # pixels_per_mm = estimate_pixels_per_mm(img_width)  # ~ rough default
    #     pixels_per_mm = 220 / 8.2
    #     # Convert to mm
    #     depth_mm = tread_depth_pixels / pixels_per_mm
        
    #     print(f"Image: {single_img}")
    #     print(f"  Relative depth: {tread_depth_pixels:.2f} pixels")
    #     print(f"  Estimated pixels per mm: {pixels_per_mm:.2f}")
    #     print(f"  Estimated tread depth: {depth_mm:.1f} mm")
    #     print(f"  Condition: {get_tire_condition(depth_mm)}\n")
    #     print("*" * 50)
    #     # Visualize (unchanged)
    #     # visualize(img, depth_map, groove_mask, output_path=f"output_{idx+1}.png")
    #     visualize(
    #         img, depth_map, groove_mask,
    #         tread_depth_pixels, pixels_per_mm, depth_mm, get_tire_condition(depth_mm),
    #         output_path=f"output_{idx+1}.png"
    #     )sssz