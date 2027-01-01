import rclpy

from rclpy.node import Node
from geometry_msgs.msg import PointStamped
from std_msgs.msg import String

from simulation_scenarios.trajectories import (
    straight,
    circle,
    zigzag,
    sudden_turn,
)


class ScenarioRunner(Node):
    def __init__(self):
        super().__init__("scenario_runner")

        self.declare_parameter("pattern", "straight")
        self.declare_parameter("speed", 1.0)
        self.declare_parameter("duration", 30.0)
        self.declare_parameter("radius", 5.0)
        self.declare_parameter("leg_length", 5.0)
        self.declare_parameter("turn_time", 10.0)

        self.pattern = self.get_parameter("pattern").value
        self.speed = self.get_parameter("speed").value
        self.duration = self.get_parameter("duration").value
        self.radius = self.get_parameter("radius").value
        self.leg_length = self.get_parameter("leg_length").value
        self.turn_time = self.get_parameter("turn_time").value

        self.validate_parameters()

        self.reference_pub = self.create_publisher(
            PointStamped, "/experiment/reference", 10
        )

        self.status_pub = self.create_publisher(String, "/experiment/status", 10)

        self.start_time = None

        self.timer = self.create_timer(0.1, self.update)

        self.get_logger().info(f"Scenario configured: {self.pattern}")

    def validate_parameters(self):

        patterns = ("straight", "circle", "zigzag", "sudden_turn")

        if self.pattern not in patterns:
            raise ValueError("Unknown trajectory pattern")

        if self.speed < 0 or self.duration <= 0:
            raise ValueError("Invalid speed or duration")

        if self.radius <= 0 or self.leg_length <= 0:
            raise ValueError("Invalid trajectory dimensions")

        if self.turn_time < 0:
            raise ValueError("Invalid turn time")

    def get_reference(self, t):

        if self.pattern == "straight":
            return straight(t, self.speed)

        if self.pattern == "circle":
            return circle(t, self.speed, self.radius)

        if self.pattern == "zigzag":
            return zigzag(t, self.speed, self.leg_length)

        return sudden_turn(t, self.speed, self.turn_time)

    def update(self):

        now = self.get_clock().now()

        if self.start_time is None:
            self.start_time = now
            self.publish_status("RUNNING")

        elapsed = (now - self.start_time).nanoseconds / 1e9

        if elapsed >= self.duration:
            self.publish_status("COMPLETED")
            self.timer.cancel()
            return

        x, y = self.get_reference(elapsed)

        msg = PointStamped()

        msg.header.stamp = now.to_msg()
        msg.header.frame_id = "experiment_reference"

        msg.point.x = float(x)
        msg.point.y = float(y)
        msg.point.z = 0.0

        self.reference_pub.publish(msg)

    def publish_status(self, status):

        msg = String()
        msg.data = status

        self.status_pub.publish(msg)

        self.get_logger().info(f"Experiment status: {status}")


def main(args=None):
    rclpy.init(args=args)

    node = ScenarioRunner()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
