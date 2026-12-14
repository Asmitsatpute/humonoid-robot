#!/usr/bin/env python3

from launch import LaunchDescription
from launch.actions import LogInfo, TimerAction
from launch_ros.actions import Node


def generate_launch_description():

    system_manager = Node(
        package="simuone_system_manager",
        executable="system_manager",
        name="simuone_system_manager",
        output="screen",
        emulate_tty=True,
        respawn=True,
        respawn_delay=3.0,
    )

    speech_node = TimerAction(
        period=3.0,
        actions=[
            Node(
                package="simuone_speech",
                executable="speech_node",
                name="simuone_speech",
                output="screen",
                emulate_tty=True,
                respawn=True,
                respawn_delay=3.0,
            )
        ],
    )

    employee_recognition = TimerAction(
        period=5.0,
        actions=[
            Node(
                package="simuone_face_recognition",
                executable="employee_recognition",
                name="simuone_employee_recognition",
                output="screen",
                emulate_tty=True,
                respawn=True,
                respawn_delay=3.0,
            )
        ],
    )

    return LaunchDescription([
        LogInfo(msg="Starting complete Simu-One system..."),
        system_manager,
        speech_node,
        employee_recognition,
    ])
