#!/bin/bash
set -e

PROJECT_DIR="$HOME/simuone_ws/firmware/pico"
BUILD_DIR="$PROJECT_DIR/build"
UF2="$BUILD_DIR/simuone_pico.uf2"
BRIDGE="$HOME/simuone_ws/simuone_display_bridge.py"

echo "=== Simu-One Pico Flash ==="

cd "$BUILD_DIR"

echo "[1/6] Configuring..."
cmake ..

echo "[2/6] Building..."
make -j4

echo "[3/6] Stopping old bridge/minicom..."
sudo pkill -f simuone_display_bridge.py 2>/dev/null || true
sudo pkill -f minicom 2>/dev/null || true
sleep 1

echo "[4/6] Flashing Pico..."
sudo picotool load "$UF2" -f

echo "[5/6] Rebooting Pico..."
sudo picotool reboot 2>/dev/null || true

echo "[6/6] Waiting for USB serial..."

PORT=""

for i in {1..20}; do
    PORT=$(find /dev -maxdepth 1 -name 'ttyACM*' \
        -print 2>/dev/null | sort | head -n 1)

    if [ -n "$PORT" ] && [ -e "$PORT" ]; then
        break
    fi

    sleep 1
done

if [ -z "$PORT" ] || [ ! -e "$PORT" ]; then
    echo "ERROR: Pico serial port was not found."
    echo
    echo "Check with:"
    echo "  ls -l /dev/ttyACM*"
    echo "  lsusb"
    exit 1
fi

echo
echo "==========================================="
echo " Simu-One Pico flashed successfully!"
echo "==========================================="
echo "USB      : Connected"
echo "Port     : $PORT"
echo "Display  : Firmware running"
echo

cd "$HOME/simuone_ws"

if systemctl is-active --quiet simuone.service; then
    echo "Restarting simuone.service..."
    sudo systemctl restart simuone.service
else
    echo "Starting display bridge..."
    sudo python3 "$BRIDGE"
fi
