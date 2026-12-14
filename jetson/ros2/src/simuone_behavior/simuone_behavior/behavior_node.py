import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class BehaviorNode(Node):
    def __init__(self):
        super().__init__('simuone_behavior_node')

        self.robot_state = 'IDLE'

        self.system_subscription = self.create_subscription(
            String,
            '/simuone/system_status',
            self.status_callback,
            10
        )

        self.person_subscription = self.create_subscription(
            String,
            '/simuone/person_detected',
            self.person_callback,
            10
        )

        self.guest_subscription = self.create_subscription(
            String,
            '/simuone/guest_identity',
            self.guest_callback,
            10
        )

        self.state_publisher = self.create_publisher(
            String,
            '/simuone/robot_state',
            10
        )

        self.timer = self.create_timer(2.0, self.publish_state)

        self.get_logger().info('Simu-One Behavior Engine Started')
        self.get_logger().info(f'Initial State: {self.robot_state}')

    def status_callback(self, msg):
        self.get_logger().info(f'System Status Event: {msg.data}')

        if 'active' in msg.data.lower():
            if self.robot_state == 'IDLE':
                self.robot_state = 'SYSTEM_ACTIVE'

    def person_callback(self, msg):
        self.get_logger().info(f'Person Detection Event: {msg.data}')

        if msg.data == 'Person Detected':
            self.robot_state = 'PERSON_DETECTED'

        elif msg.data == 'No Person':
            if self.robot_state == 'PERSON_DETECTED':
                self.robot_state = 'SYSTEM_ACTIVE'

    def guest_callback(self, msg):
        self.get_logger().info(f'Guest Identity Event: {msg.data}')

        if msg.data.startswith('Welcome'):
            self.robot_state = 'KNOWN_GUEST_DETECTED'

        elif msg.data == 'Unknown Guest':
            self.robot_state = 'UNKNOWN_GUEST_DETECTED'

        elif msg.data == 'No Face':
            if self.robot_state in [
                'KNOWN_GUEST_DETECTED',
                'UNKNOWN_GUEST_DETECTED'
            ]:
                self.robot_state = 'SYSTEM_ACTIVE'

    def publish_state(self):
        msg = String()
        msg.data = self.robot_state
        self.state_publisher.publish(msg)
        self.get_logger().info(f'Current Robot State: {self.robot_state}')


def main(args=None):
    rclpy.init(args=args)
    node = BehaviorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
