#!/bin/bash

echo "===================================="
echo "        SIMU-ONE STARTING"
echo "===================================="

cd /home/vivek/simuone_ws || exit 1
source /opt/ros/humble/setup.bash
source /home/vivek/simuone_ws/install/setup.bash

mkdir -p /home/vivek/simuone_ws/logs

PICO_PORT=$(ls /dev/ttyACM* 2>/dev/null | head -n 1)

if [ -z "$PICO_PORT" ]; then
    echo "ERROR: Pico not found"
    exit 1
fi

echo "Pico found at $PICO_PORT"

echo "[1/3] Starting display info updater..."
nohup bash -c '
while true; do
    PORT=$(ls /dev/ttyACM* 2>/dev/null | head -n 1)
    if [ ! -z "$PORT" ]; then
        HOUR=$(date +%H)
        MIN=$(date +%M)
        WIFI=$(nmcli -t -f active,ssid dev wifi | grep "^yes" | cut -d: -f2)
        IP=$(hostname -I | awk "{print \$1}")

        echo "TIME $HOUR $MIN" > "$PORT"
        echo "WIFI ${WIFI:-DISCONNECTED}" > "$PORT"
        echo "IP ${IP:-NO_IP}" > "$PORT"
        echo "JETSON CONNECTED" > "$PORT"
        echo "USB READY" > "$PORT"
    fi
    sleep 10
done
' > /home/vivek/simuone_ws/logs/display_info.log 2>&1 &

echo "[2/3] Starting employee recognition..."
nohup ros2 run simuone_face_recognition employee_recognition \
> /home/vivek/simuone_ws/logs/employee_recognition.log 2>&1 &

sleep 3

echo "[3/3] Starting guest display bridge..."
nohup ros2 run simuone_face_recognition guest_display_bridge \
> /home/vivek/simuone_ws/logs/guest_display_bridge.log 2>&1 &

echo "===================================="
echo "        SIMU-ONE READY"
echo "===================================="
echo "Logs: ~/simuone_ws/logs/"
