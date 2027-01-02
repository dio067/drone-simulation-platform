import csv
import json
import math
import subprocess
import threading

import rclpy
from rclpy.node import Node


class TruthLogger(Node):
    def __init__(self):
        super().__init__("truth_logger")

        self.declare_parameter("gz_pose_topic", "/world/default/dynamic_pose/info")
        self.declare_parameter("leader_model", "x500_0")
        self.declare_parameter("interceptor_model", "x500_mono_cam_1")
        self.declare_parameter("output_csv", "/tmp/truth_log.csv")

        self.gz_topic = self.get_parameter("gz_pose_topic").value
        self.leader_model = self.get_parameter("leader_model").value
        self.interceptor_model = self.get_parameter("interceptor_model").value
        self.output_csv = self.get_parameter("output_csv").value

        self.leader_pos = None
        self.interceptor_pos = None
        self.logged_names = False
        self.rows_written = 0
        self.running = True

        self.csv_file = open(self.output_csv, mode="w", newline="")
        self.writer = csv.writer(self.csv_file)
        self.writer.writerow(
            [
                "ros_time_sec",
                "leader_x",
                "leader_y",
                "leader_z",
                "interceptor_x",
                "interceptor_y",
                "interceptor_z",
                "separation_m",
            ]
        )

        # Read Gazebo poses directly so model names are preserved
        self.gz_proc = subprocess.Popen(
            ["gz", "topic", "-e", "-t", self.gz_topic, "--json-output"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        self.reader_thread = threading.Thread(target=self.read_gz_stream, daemon=True)
        self.reader_thread.start()

        # Log at 10 Hz
        self.timer = self.create_timer(0.1, self.log_row)
        self.get_logger().info(
            f"TruthLogger reading {self.gz_topic} -> writing to {self.output_csv}"
        )

    def read_gz_stream(self):
        assert self.gz_proc.stdout is not None
        for line in self.gz_proc.stdout:
            if not self.running:
                break
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue

            poses = data.get("pose", [])
            if not self.logged_names and poses:
                names = [p.get("name", "") for p in poses if p.get("name")]
                self.get_logger().info(f"Gazebo models seen: {names}")
                self.logged_names = True

            for p in poses:
                name = p.get("name", "")
                pos = p.get("position", {})
                xyz = (
                    float(pos.get("x", 0.0)),
                    float(pos.get("y", 0.0)),
                    float(pos.get("z", 0.0)),
                )
                if name == self.leader_model:
                    self.leader_pos = xyz
                elif name == self.interceptor_model:
                    self.interceptor_pos = xyz

    def log_row(self):
        if self.leader_pos is None or self.interceptor_pos is None:
            return

        now_sec = self.get_clock().now().nanoseconds / 1e9
        lx, ly, lz = self.leader_pos
        ix, iy, iz = self.interceptor_pos
        sep = math.dist(self.leader_pos, self.interceptor_pos)

        self.writer.writerow(
            [
                f"{now_sec:.3f}",
                f"{lx:.4f}",
                f"{ly:.4f}",
                f"{lz:.4f}",
                f"{ix:.4f}",
                f"{iy:.4f}",
                f"{iz:.4f}",
                f"{sep:.4f}",
            ]
        )
        self.csv_file.flush()
        self.rows_written += 1

        if self.rows_written % 20 == 0:
            self.get_logger().info(
                f"Logged {self.rows_written} rows | Leader=({lx:.2f}, {ly:.2f}, {lz:.2f}) | Sep={sep:.2f} m"
            )

    def destroy_node(self):
        self.running = False
        if self.gz_proc.poll() is None:
            self.gz_proc.terminate()
        self.csv_file.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = TruthLogger()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
