#!/bin/bash
# ===============================================================
# RoboBoat 2026 – Localization Sanity Check (ROS2 Jazzy)
# Run AFTER starting simulation and localization (in any order).
# This script waits for /clock and sensors before checking EKF.
# ===============================================================

set -e

echo
echo "RoboBoat Localization Sanity Check"
echo "==============================================================="

# --- Helper: wait for a topic to become available and publish once ---
wait_for_topic() {
  local TOPIC="$1"
  local LABEL="$2"
  local TIMEOUT="${3:-30}"  # seconds

  echo "[wait] Waiting for topic: ${TOPIC} (${LABEL}) ..."
  SECS=0
  while ! ros2 topic list | grep -q "^${TOPIC}$"; do
    sleep 1
    SECS=$((SECS+1))
    if [ "$SECS" -ge "$TIMEOUT" ]; then
      echo " Timeout waiting for ${TOPIC}"
      return 1
    fi
  done

  # try one message if it's not /tf (which is latched/many)
  if [[ "${TOPIC}" != "/tf" && "${TOPIC}" != "/tf_static" ]]; then
    if ! ros2 topic echo "${TOPIC}" -n 1 >/dev/null 2>&1; then
      echo " ${TOPIC} exists but no messages received"
      return 1
    fi
  fi

  echo " ${TOPIC} is active"
  return 0
}

# --- 1) Wait for simulated time (/clock) ---
wait_for_topic "/clock" "Simulated clock" 60 || exit 1

# --- 2) Wait for sensors from sim ---
wait_for_topic "/imu" "IMU" 30 || exit 1
wait_for_topic "/gps/fix" "GPS" 30 || exit 1

# --- 3) Check EKF output ---
echo
echo "[check] Looking for EKF odometry at /odometry/filtered ..."
if ros2 topic echo /odometry/filtered -n 1 >/dev/null 2>&1; then
  echo " EKF is publishing /odometry/filtered"
else
  echo " No data on /odometry/filtered"
  exit 1
fi

# --- 4) Check TF transform odom -> base_link ---
echo
echo "[check] Checking TF transform (odom -> base_link) ..."
if ros2 run tf2_ros tf2_echo odom base_link --once >/dev/null 2>&1; then
  echo " TF transform odom -> base_link exists"
else
  echo " TF transform odom -> base_link not found"
  exit 1
fi

# --- 5) Produce TF tree diagram (frames.pdf) ---
echo
echo "[info] Generating TF frame diagram (frames.pdf) ..."
if ros2 run tf2_tools view_frames >/dev/null 2>&1; then
  echo " frames.pdf created in current directory"
else
  echo " Could not generate frames.pdf (non-fatal)"
fi

# --- 6) Optional RViz visualization ---
echo
echo "[info] Launching RViz (optional). Close window to finish."
echo "     (Press Ctrl+C to skip RViz.)"
rviz2 -d "$(ros2 pkg prefix localization_pkg)/share/localization_pkg/rviz/localization.rviz" || true

echo
echo "==============================================================="
echo " Sanity check complete."
