import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2
from nav_msgs.msg import Odometry
from std_msgs.msg import Float64
import sensor_msgs_py.point_cloud2 as pc2
import numpy as np
import math

class LidarGapGPSNavigator(Node):
    def __init__(self):
        super().__init__('lidar_gap_gps_navigator')

        # Publish to both thrusters
        self.left_thruster_pub = self.create_publisher(
            Float64,
            '/roboboatmodel/roboboat/joint/left_thruster_joint/cmd_thrust',
            10
        )
        self.right_thruster_pub = self.create_publisher(
            Float64,
            '/roboboatmodel/roboboat/joint/right_thruster_joint/cmd_thrust',
            10
        )

        # Subscribe to LiDAR and GPS-based odometry
        self.create_subscription(PointCloud2, '/velodyne_points', self.lidar_callback, 10)
        self.create_subscription(Odometry, '/odometry/filtered', self.odom_callback, 10)

        # Control parameters
        self.safe_distance = 2.5       # meters
        self.max_thrust = 1.0          # max motor command
        self.turn_gain = 0.02          # turn strength
        self.forward_gain = 0.8        # forward power

        # Position storage
        self.position = None

        self.get_logger().info("Lidar-GPS gap navigation node started.")

    def odom_callback(self, msg: Odometry):
        # Save the boat’s current position (x, y)
        self.position = msg.pose.pose.position

    def lidar_callback(self, msg: PointCloud2):
        # Convert LiDAR data to array of points
        points = np.array(list(pc2.read_points(msg, field_names=('x', 'y', 'z'), skip_nans=True)))

        # Stop if no points received
        if len(points) == 0:
            self.stop_boat()
            return

        # Get each point’s angle and distance
        angles = np.arctan2(points[:, 1], points[:, 0])
        dists = np.sqrt(points[:, 0] ** 2 + points[:, 1] ** 2)

        # Sort by angle (left → right)
        order = np.argsort(angles)
        angles = angles[order]
        dists = dists[order]

        # Find open-water points farther than the safe distance
        free_mask = dists > self.safe_distance
        free_indices = np.where(free_mask)[0]

        # Stop if no clear area found
        if len(free_indices) == 0:
            self.stop_boat()
            self.get_logger().warn("No safe gaps detected.")
            return

        # Group consecutive free points into gaps
        gaps = []
        start = free_indices[0]
        for i in range(1, len(free_indices)):
            if free_indices[i] != free_indices[i - 1] + 1:
                end = free_indices[i - 1]
                gaps.append((start, end))
                start = free_indices[i]
        gaps.append((start, free_indices[-1]))

        # Pick the largest angular gap
        largest_gap = max(gaps, key=lambda g: angles[g[1]] - angles[g[0]])
        gap_start, gap_end = largest_gap

        # Aim for the middle of that gap
        mid_angle = (angles[gap_start] + angles[gap_end]) / 2.0

        # Turn and forward commands
        turn_cmd = -self.turn_gain * mid_angle
        forward_cmd = self.forward_gain

        # Compute thruster power
        left_thrust = forward_cmd + turn_cmd
        right_thrust = forward_cmd - turn_cmd

        # Limit thruster values
        left_thrust = max(min(left_thrust, self.max_thrust), -self.max_thrust)
        right_thrust = max(min(right_thrust, self.max_thrust), -self.max_thrust)

        # Create and publish thruster messages
        left_msg = Float64();  left_msg.data = float(left_thrust)
        right_msg = Float64(); right_msg.data = float(right_thrust)
        self.left_thruster_pub.publish(left_msg)
        self.right_thruster_pub.publish(right_msg)

        # Print simple info
        if self.position is not None:
            self.get_logger().info(
                f"Pos: ({self.position.x:.2f}, {self.position.y:.2f}) | "
                f"Gap Angle: {math.degrees(mid_angle):.1f}° | "
                f"L={left_thrust:.2f} R={right_thrust:.2f}"
            )

    def stop_boat(self):
        # Stop both thrusters
        left_msg = Float64();  left_msg.data = 0.0
        right_msg = Float64(); right_msg.data = 0.0
        self.left_thruster_pub.publish(left_msg)
        self.right_thruster_pub.publish(right_msg)

def main(args=None):
    rclpy.init(args=args)
    node = LidarGapGPSNavigator()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
