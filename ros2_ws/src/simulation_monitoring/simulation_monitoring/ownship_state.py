import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from px4_msgs.msg import VehicleLocalPosition
from simulation_interfaces.msg import VehicleState
from simulation_utils.coordinates import ned_to_enu


class OwnshipState(Node):
    def __init__(self):
        super().__init__("ownship_state")

        self.declare_parameter("vehicle_id", "vehicle_1")

        self.declare_parameter("input_topic", "/fmu/out/vehicle_local_position_v1")

        self.vehicle_id = self.get_parameter("vehicle_id").value

        input_topic = self.get_parameter("input_topic").value

        self.state_pub = self.create_publisher(VehicleState, "state", 10)

        self.position_sub = self.create_subscription(
            VehicleLocalPosition,
            input_topic,
            self.position_callback,
            qos_profile_sensor_data,
        )

        self.get_logger().info(f"State monitoring started for {self.vehicle_id}")

    def position_callback(self, msg):

        state = VehicleState()

        state.header.stamp = self.get_clock().now().to_msg()

        state.header.frame_id = f"{self.vehicle_id}/local_enu"

        state.vehicle_id = self.vehicle_id

        state.sample_timestamp_us = msg.timestamp_sample

        position = ned_to_enu(msg.x, msg.y, msg.z)

        velocity = ned_to_enu(msg.vx, msg.vy, msg.vz)

        state.position_valid = (
            msg.xy_valid and msg.z_valid and all(math.isfinite(v) for v in position)
        )

        state.velocity_valid = (
            msg.v_xy_valid and msg.v_z_valid and all(math.isfinite(v) for v in velocity)
        )

        state.position.x = position[0]
        state.position.y = position[1]
        state.position.z = position[2]

        state.velocity.x = velocity[0]
        state.velocity.y = velocity[1]
        state.velocity.z = velocity[2]

        self.state_pub.publish(state)


def main(args=None):
    rclpy.init(args=args)

    node = OwnshipState()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
