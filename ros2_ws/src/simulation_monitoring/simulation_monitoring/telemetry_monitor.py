import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from px4_msgs.msg import BatteryStatus


class TelemetryMonitor(Node):
    def __init__(self):
        super().__init__("telemetry_monitor")

        self.declare_parameter("battery_topic", "/fmu/out/battery_status_v1")

        battery_topic = self.get_parameter("battery_topic").value

        self.battery_subscription = self.create_subscription(
            BatteryStatus, battery_topic, self.battery_callback, qos_profile_sensor_data
        )

        self.get_logger().info(f"Monitoring battery telemetry on {battery_topic}")

    def battery_callback(self, msg):
        voltage = msg.voltage_v
        current = msg.current_a
        remaining = msg.remaining

        if math.isfinite(remaining) and 0 <= remaining <= 1:
            percentage = f"{remaining * 100:.1f}%"
        else:
            percentage = "Unknown"

        self.get_logger().info(
            f"Battery: {percentage} | "
            f"Voltage: {voltage:.2f} V | "
            f"Current: {current:.2f} A",
            throttle_duration_sec=2.0,
        )


def main(args=None):
    rclpy.init(args=args)

    node = TelemetryMonitor()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
