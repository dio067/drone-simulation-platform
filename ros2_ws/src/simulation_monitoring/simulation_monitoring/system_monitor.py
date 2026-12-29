import rclpy
from rclpy.node import Node


class SystemMonitor(Node):
    def __init__(self):
        super().__init__("system_monitor")  # Node name

        self.counter = 0

        self.timer = self.create_timer(1.0, self.timer_callback)

        self.get_logger().info("System monitor started")

    def timer_callback(self):
        self.counter += 1

        self.get_logger().info(f"System monitor running: {self.counter}")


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
