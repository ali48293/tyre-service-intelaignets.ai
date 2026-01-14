# Maps host port 8080 to container port 5000
# Allows access to host machine

docker run -d \
  -p 8080:5000 \
  --add-host=host.docker.internal:host-gateway \
  --env-file .env \
  --name damage-detection-container \
  damage-detection
