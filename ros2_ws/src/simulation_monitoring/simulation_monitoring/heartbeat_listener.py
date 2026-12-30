import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import UInt64


class HeartbeatListener(Node):
    def __init__(self):
        super().__init__("heartbeat_listener")

        self.declare_parameter("timeout_sec", 3.0)

        self.last_received = time.monotonic()
        self.timed_out = False

        self.subscription = self.create_subscription(
            UInt64, "/monitor/heartbeat", self.heartbeat_callback, 10
        )

        self.timer = self.create_timer(1.0, self.check_heartbeat)

        self.get_logger().info("Heartbeat listener started")

    def heartbeat_callback(self, msg):
        self.last_received = time.monotonic()

        if self.timed_out:
            self.get_logger().info("Heartbeat recovered")
            self.timed_out = False

        self.get_logger().info(f"Received heartbeat: {msg.data}")

    def check_heartbeat(self):
        timeout = self.get_parameter("timeout_sec").value

        elapsed = time.monotonic() - self.last_received

        if elapsed > timeout and not self.timed_out:
            self.get_logger().warning("Heartbeat lost!")
            self.timed_out = True


def main(args=None):
    rclpy.init(args=args)

    node = HeartbeatListener()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
