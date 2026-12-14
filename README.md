# Simu One — Humanoid Robot

Simu One is a humanoid robotics project developed using NVIDIA Jetson Orin Nano, ROS 2 Humble, and Raspberry Pi Pico.

## Hardware

- NVIDIA Jetson Orin Nano 8GB
- Raspberry Pi Pico
- PCA9685 PWM servo controllers
- 16 servo motors
- Camera, microphone, speaker, and display

## Software

- Ubuntu 22.04
- ROS 2 Humble
- Python and C
- AI voice assistant
- Face recognition
- Motion Studio dashboard

## Repository Structure

- `jetson/ros2/src/` — ROS 2 packages
- `jetson/ai/` — AI voice assistant and clap control
- `jetson/dashboard/` — Motion Studio dashboard
- `jetson/config/` — Robot pose configuration
- `firmware/pico/` — Raspberry Pi Pico firmware

## Features

- Voice interaction
- Face detection and recognition
- Servo motion control
- Clap-triggered actions
- Robot status management
- Web-based motion control dashboard

## Build Notes

ROS 2 packages are intended for a ROS 2 Humble workspace.

Pico firmware uses the Raspberry Pi Pico SDK and additional display libraries. Third-party dependencies are not bundled in this repository.

## Project Status

Active development.
