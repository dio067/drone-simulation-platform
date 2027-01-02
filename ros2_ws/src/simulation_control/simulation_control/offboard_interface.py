import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from geometry_msgs.msg import PointStamped
from px4_msgs.msg import (
    OffboardControlMode,
    TrajectorySetpoint,
    VehicleCommand,
    VehicleStatus,
)
from std_msgs.msg import String

from simulation_utils.coordinates import enu_to_ned


class OffboardInterface(Node):
    def __init__(self):
        super().__init__("offboard_interface")

        self.declare_parameter("fmu_prefix", "")
        self.declare_parameter("target_system", 1)
        self.declare_parameter("takeoff_altitude_m", 4.0)

        prefix = self.get_parameter("fmu_prefix").value.rstrip("/")
        self.target_system = int(self.get_parameter("target_system").value)
        self.takeoff_alt = float(self.get_parameter("takeoff_altitude_m").value)

        # Sole publisher to PX4 /fmu/in/* for this vehicle
        self.offboard_mode_pub = self.create_publisher(
            OffboardControlMode, f"{prefix}/fmu/in/offboard_control_mode", 10
        )
        self.setpoint_pub = self.create_publisher(
            TrajectorySetpoint, f"{prefix}/fmu/in/trajectory_setpoint", 10
        )
        self.command_pub = self.create_publisher(
            VehicleCommand, f"{prefix}/fmu/in/vehicle_command", 10
        )

        # Read PX4 status so we know if ARM + OFFBOARD actually succeeded
        self.status_sub_px4 = self.create_subscription(
            VehicleStatus,
            f"{prefix}/fmu/out/vehicle_status_v1",
            self.vehicle_status_callback,
            qos_profile_sensor_data,
        )

        # Listen to your existing scenario_runner topics
        self.ref_sub = self.create_subscription(
            PointStamped, "/experiment/reference", self.reference_callback, 10
        )
        self.status_sub = self.create_subscription(
            String, "/experiment/status", self.status_callback, 10
        )

        self.target_enu = [0.0, 0.0, self.takeoff_alt]
        self.ticks = 0
        self.arming_state = 0
        self.nav_state = 0
        self.got_status = False
        self.landing = False

        # 20 Hz control loop (every 0.05 s)
        self.timer = self.create_timer(0.05, self.control_loop)
        self.get_logger().info(
            f"OffboardInterface ready (prefix='{prefix}', takeoff={self.takeoff_alt} m)"
        )

    def now_us(self) -> int:
        return int(self.get_clock().now().nanoseconds / 1000)

    def vehicle_status_callback(self, msg: VehicleStatus):
        self.arming_state = msg.arming_state
        self.nav_state = msg.nav_state
        self.got_status = True

    def reference_callback(self, msg: PointStamped):
        if self.landing:
            return
        self.target_enu = [msg.point.x, msg.point.y, self.takeoff_alt]

    def status_callback(self, msg: String):
        if msg.data == "RUNNING":
            self.landing = False
            self.get_logger().info(
                "Scenario RUNNING — following /experiment/reference!"
            )
        elif msg.data == "COMPLETED" and not self.landing:
            self.landing = True
            self.get_logger().info("Scenario COMPLETED — commanding PX4 LAND.")
            self.send_vehicle_command(VehicleCommand.VEHICLE_CMD_NAV_LAND)

    def send_vehicle_command(
        self, command: int, param1: float = 0.0, param2: float = 0.0
    ):
        msg = VehicleCommand()
        msg.timestamp = self.now_us()
        msg.param1 = param1
        msg.param2 = param2
        msg.command = command
        msg.target_system = self.target_system
        msg.target_component = 1
        msg.source_system = 1
        msg.source_component = 1
        msg.from_external = True
        self.command_pub.publish(msg)

    def publish_offboard_mode(self):
        msg = OffboardControlMode()
        msg.timestamp = self.now_us()
        msg.position = True
        msg.velocity = False
        msg.acceleration = False
        msg.attitude = False
        msg.body_rate = False
        self.offboard_mode_pub.publish(msg)

    def publish_setpoint(self):
        north, east, down = enu_to_ned(*self.target_enu)
        msg = TrajectorySetpoint()
        msg.timestamp = self.now_us()
        msg.position = [float(north), float(east), float(down)]
        msg.yaw = 0.0
        self.setpoint_pub.publish(msg)

    def control_loop(self):
        if self.landing:
            return

        self.publish_offboard_mode()
        self.publish_setpoint()

        # After 1 s of setpoints, retry OFFBOARD + ARM every 1 s until confirmed
        is_offboard = self.nav_state == VehicleStatus.NAVIGATION_STATE_OFFBOARD
        is_armed = self.arming_state == VehicleStatus.ARMING_STATE_ARMED

        if self.ticks >= 20 and self.ticks % 20 == 0 and not (is_offboard and is_armed):
            if not is_offboard:
                self.send_vehicle_command(
                    VehicleCommand.VEHICLE_CMD_DO_SET_MODE, param1=1.0, param2=6.0
                )
            if not is_armed:
                self.send_vehicle_command(
                    VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, param1=1.0
                )
            self.get_logger().info(
                f"Requesting OFFBOARD + ARM (got_status={self.got_status}, "
                f"nav_state={self.nav_state}, arming_state={self.arming_state})"
            )

        self.ticks += 1


def main(args=None):
    rclpy.init(args=args)
    node = OffboardInterface()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
