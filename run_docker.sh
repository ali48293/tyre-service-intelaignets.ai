#!/bin/bash
# Run the docker container using host networking to allow access to local DB
# and avoid port mapping issues.
docker run -d \
  --network host \
  --name damage-detection-container \
  damage-detection

echo "Container started. Logs:"
docker logs -f damage-detection-container


