#!/bin/bash
# Run the docker container using host networking to allow access to local DB
# and avoid port mapping issues.
# docker run -d \
#   --network host \
#   --name damage-detection-container \
#   damage-detection

# echo "Container started. Logs:"
# docker logs -f damage-detection-container


docker run -d \
  -p 8080:5000 \  # Maps host port 8080 to container port 5000
  --add-host=host.docker.internal:host-gateway \ # Allows access to host machine
  --name damage-detection-container \
  damage-detection