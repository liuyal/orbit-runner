#!/bin/bash

# ================================================================
# Script Name: docker_setup.sh
# Description: Setup script for Docker environment
# Author: Jerry
# License: MIT
# ================================================================

show_help() {
  echo "Usage: $0 [OPTIONS]"
  echo ""
  echo "Options:"
  echo "  -h, --help            Show this help message and exit"
  echo "  -c, --clean-containers  Stop and remove Orbit Docker containers"
  echo "  -i, --clean-images      Remove Orbit Docker images"
  echo "  -p, --stop            Stop and remove all Docker containers"
  echo "  -b, --build           Build Docker images"
  echo "  -s, --start           Start Docker containers"
  echo "  -f, --force-recreate  Force recreate containers on start"
  echo
}

ORBIT_NAMES=(orbit-runner-frontend orbit-runner-backend mongodb)


# Load environment variables from .env file if it exists
if [ -f ../env/.env ]; then
  echo "Loading environment variables from .env file..."
  set -a
  source ../env/.env
  set +a
fi

# Parse arguments
ARGS=("$@")
for ((i=0; i<$#; i++)); do
  arg="${ARGS[$i]}"

  if [[ "$arg" == "--help" || "$arg" == "-h" ]]; then
    show_help
    exit 0

  elif [[ "$arg" == "--clean-containers" || "$arg" == "-c" ]]; then
    CLEAN_CONTAINERS_FLAG="--clean-containers"

  elif [[ "$arg" == "--clean-images" || "$arg" == "-i" ]]; then
    CLEAN_IMAGES_FLAG="--clean-images"

  elif [[ "$arg" == "--stop" || "$arg" == "-p" ]]; then
    STOP_FLAG="--stop"

  elif [[ "$arg" == "--build" || "$arg" == "-b" ]]; then
    BUILD_FLAG="--build"

  elif [[ "$arg" == "--start" || "$arg" == "-s" ]]; then
    START_FLAG="--start"

  elif [[ "$arg" == "--force-recreate" || "$arg" == "-f" ]]; then
    FORCE_RECREATE_FLAG="--force-recreate"
  fi
done

if [[ -n "$STOP_FLAG" ]]; then
  echo "Cleaning up existing Docker containers..."
  docker stop $(docker ps -q)
  docker rm -f $(docker ps -aq)
  echo "Docker containers cleanup complete"
fi

if [[ -n "$CLEAN_CONTAINERS_FLAG" ]]; then
  echo "Cleaning up Docker containers..."
  for name in "${ORBIT_NAMES[@]}"; do
    docker rm -f "$name" >/dev/null 2>&1 && echo "Removed container $name"
  done
  echo "Docker container cleanup complete"
fi

if [[ -n "$CLEAN_IMAGES_FLAG" ]]; then
  echo "Cleaning up Docker images..."
  for name in "${ORBIT_NAMES[@]}"; do
    docker image rm -f "$name:latest" >/dev/null 2>&1 && echo "Removed image $name:latest"
  done
  echo "Docker image cleanup complete"
fi

if [[ -n "$BUILD_FLAG" ]]; then
  echo "Building docker images..."
  docker compose -f docker-compose.yml build || exit $?
fi

if [[ -n "$START_FLAG" ]]; then
  # Shared network with the landing portal (orbit-landing repo)
  docker network inspect orbit-net >/dev/null 2>&1 || docker network create orbit-net || exit $?
  echo "Starting Docker containers..."
  docker compose -f docker-compose.yml up -d $FORCE_RECREATE_FLAG || exit $?
  echo "Orbit is served at /runner/ through the landing portal (orbit-landing)"
fi

echo "Docker setup complete"
