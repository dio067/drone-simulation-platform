import rclpy
from rclpy.node import Node
from std_msgs.msg import UInt64


class SystemMonitor(Node):
    def __init__(self):
        super().__init__("system_monitor")  # Node name

        self.counter = 0

        self.heartbeat_pub = self.create_publisher(UInt64, "/monitor/heartbeat", 10)

        self.timer = self.create_timer(1.0, self.timer_callback)

        self.get_logger().info("System monitor started")

    def timer_callback(self):
        self.counter += 1

        msg = UInt64()
        msg.data = self.counter

        self.heartbeat_pub.publish(msg)
        self.get_logger().info(f"Published heartbeat: {msg.data}")


def main(args=None):
    rclpy.init(args=args)

    node = SystemMonitor()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
