import grpc
import base64
import os
import sys

# Make app/ importable
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_DIR)

from app.transport.grpc.generated import (
    tyre_damage_pb2,
    tyre_damage_pb2_grpc
)

# ---------------------------
# Configuration
# ---------------------------
GRPC_HOST = "localhost:50051"  # change if needed
IMAGE_PATH = os.path.join(os.path.dirname(__file__), "a.png")

def load_image_bytes(path: str) -> bytes:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Image not found: {path}")

    with open(path, "rb") as f:
        return f.read()

def main():
    image_bytes = load_image_bytes(IMAGE_PATH)

    print(f"Loaded image: {IMAGE_PATH}")
    print(f"Image size: {len(image_bytes)} bytes")

    # Create channel
    channel = grpc.insecure_channel(GRPC_HOST)

    # Create stub
    stub = tyre_damage_pb2_grpc.TyreDamageServiceStub(channel)

    # Build request
    request = tyre_damage_pb2.DetectDamageRequest(
        image_bytes=image_bytes
    )

    # Call RPC
    try:
        response = stub.DetectDamage(request)
    except grpc.RpcError as e:
        print("gRPC error:")
        print(f"  code: {e.code()}")
        print(f"  details: {e.details()}")
        return

    # Print response
    print("\n--- Response ---")
    print(f"Process ID       : {response.process_id}")
    print(f"Start Time       : {response.start_time}")
    print(f"End Time         : {response.end_time}")
    print(f"Input Image URL  : {response.input_image_url}")
    print(f"Output JSON URL  : {response.output_json_url}")


if __name__ == "__main__":
    main()
