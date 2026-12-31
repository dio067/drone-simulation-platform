import cv2
import rclpy

from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


class ImageViewer(Node):
    def __init__(self):
        super().__init__("image_viewer")

        self.declare_parameter("image_topic", "/camera/image_raw")

        image_topic = self.get_parameter("image_topic").value

        self.bridge = CvBridge()

        self.subscription = self.create_subscription(
            Image, image_topic, self.image_callback, qos_profile_sensor_data
        )

        self.get_logger().info(f"Listening to {image_topic}")

    def image_callback(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")

            cv2.imshow("Simulation Camera", frame)
            cv2.waitKey(1)

        except Exception as error:
            self.get_logger().error(str(error), throttle_duration_sec=2.0)


def main(args=None):
    rclpy.init(args=args)

    node = ImageViewer()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        cv2.destroyAllWindows()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
