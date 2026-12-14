# Simu-One System Manager v1.0

## 1. Purpose

The Simu-One System Manager is the central coordination layer running on the Jetson.

It collects subsystem status from ROS 2 nodes, maintains one shared robot state, and sends display updates to the Raspberry Pi Pico.

Only the System Manager is allowed to communicate directly with the Pico serial port.

---

## 2. Final Architecture

```text
Vision Node
Motion Node
Speech Node
Navigation Node
Battery Node
Health Monitor
Network Manager
        │
        ▼
Simu-One System Manager
        │
        ▼
Shared RobotState
        │
        ▼
DisplayManager
        │
        ▼
PicoSerialManager
        │
        ▼
Raspberry Pi Pico
        │
        ▼
Simu-One Display
