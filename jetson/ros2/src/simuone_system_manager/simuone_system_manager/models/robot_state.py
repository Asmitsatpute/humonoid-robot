from dataclasses import dataclass, field
from threading import RLock


@dataclass
class NetworkState:
    wifi_connected: bool = False
    wifi_ssid: str = "DISCONNECTED"
    ip_address: str = "NO_IP"
    jetson_connected: bool = True
    usb_ready: bool = False


@dataclass
class VisionState:
    camera_connected: bool = False
    frames_active: bool = False
    recognition_ready: bool = False
    face_detected: bool = False
    database_count: int = 0
    last_guest: str = "NONE"


@dataclass
class MotionState:
    controller_connected: bool = False
    driver_ready: bool = False
    servos_enabled: bool = False
    active_motion: str = "IDLE"
    sequence_status: str = "IDLE"
    last_command: str = "NONE"


@dataclass
class SpeechState:
    output_connected: bool = False
    tts_ready: bool = False
    playing: bool = False
    device: str = "NONE"
    volume: int = 100
    last_phrase: str = "NONE"


@dataclass
class NavigationState:
    connected: bool = False
    status: str = "OFFLINE"
    localization_ready: bool = False
    map_loaded: bool = False
    goal_active: bool = False
    current_goal: str = "NONE"
    last_error: str = "NONE"


@dataclass
class BatteryState:
    connected: bool = False
    percent: int = 100
    voltage: float = 0.0
    current: float = 0.0
    temperature: float = 0.0
    charging: bool = False
    last_error: str = "NONE"


@dataclass
class CanState:
    connected: bool = False
    interface_name: str = "can0"
    interface_up: bool = False
    bitrate: int = 0
    bus_state: str = "OFFLINE"
    rx_count: int = 0
    tx_count: int = 0
    error_count: int = 0
    last_message: str = "NONE"
    last_error: str = "NONE"


@dataclass
class Stm32State:
    connected: bool = False
    controller_id: str = "NONE"
    firmware_version: str = "UNKNOWN"
    communication: str = "OFFLINE"
    heartbeat_active: bool = False
    motor_power_enabled: bool = False
    emergency_stop: bool = False
    last_message: str = "NONE"
    last_error: str = "NONE"


@dataclass
class SafetyState:
    ready: bool = False
    emergency_stop: bool = False
    motion_allowed: bool = False
    fault_active: bool = False
    fault_code: str = "NONE"
    last_event: str = "NONE"


@dataclass
class HealthState:
    robot_ready: bool = False
    status: str = "STARTING"
    cpu_percent: float = 0.0
    ram_percent: float = 0.0
    disk_free_percent: float = 100.0
    temperature_c: float = 0.0
    pico_connected: bool = False
    last_error: str = "NONE"


@dataclass
class GreetingState:
    active: bool = False
    identity: str = ""
    greeting: str = ""
    name: str = ""
    speech_complete: bool = False
    motion_complete: bool = False


@dataclass
class RobotState:
    network: NetworkState = field(default_factory=NetworkState)
    vision: VisionState = field(default_factory=VisionState)
    motion: MotionState = field(default_factory=MotionState)
    speech: SpeechState = field(default_factory=SpeechState)
    navigation: NavigationState = field(default_factory=NavigationState)
    battery: BatteryState = field(default_factory=BatteryState)
    can: CanState = field(default_factory=CanState)
    stm32: Stm32State = field(default_factory=Stm32State)
    safety: SafetyState = field(default_factory=SafetyState)
    health: HealthState = field(default_factory=HealthState)
    greeting: GreetingState = field(default_factory=GreetingState)

    def __post_init__(self) -> None:
        self._lock = RLock()

    def lock(self) -> RLock:
        return self._lock
