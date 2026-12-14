import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class SystemStatusNode(Node):
    def __init__(self):
        super().__init__('simuone_system_status')

        self.publisher_ = self.create_publisher(
            String,
            '/simuone/system_status',
            10
        )

        self.timer = self.create_timer(2.0, self.status_callback)
        self.counter = 0

        self.get_logger().info('Simu-One System Status Node Started')

    def status_callback(self):
        self.counter += 1

        msg = String()
        msg.data = f'Simu-One ROS2 system active | heartbeat: {self.counter}'

        self.publisher_.publish(msg)
        self.get_logger().info(msg.data)


def main(args=None):
    rclpy.init(args=args)
    node = SystemStatusNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
