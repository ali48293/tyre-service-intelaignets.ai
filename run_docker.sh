# Maps host port 8080 to container port 5000
# Allows access to host machine

docker run -d \
  --name tyre_detection_optimized \
  -p 5000:5000 \
  --add-host=host.docker.internal:host-gateway \
  -e POSTGRES_SERVER=host.docker.internal \
  --env-file .env \
  tyre_detection_optimized