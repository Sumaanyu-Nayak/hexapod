#!/bin/bash
# Run LiDAR and GPS publishers in parallel

./lidar.sh &
LIDAR_PID=$!

./gps.sh &
GPS_PID=$!

echo "Started LiDAR (PID: $LIDAR_PID) and GPS (PID: $GPS_PID)"
echo "Press Ctrl+C to stop both..."

# Wait for both processes
wait $LIDAR_PID $GPS_PID