# ROS timestamp and coordinate frame
std_msgs/Header header

# Vehicle identity
string vehicle_id

# Local position in ENU coordinates, metres
geometry_msgs/Point position

# Local velocity in ENU coordinates, metres per second
geometry_msgs/Vector3 velocity

# Measurement validity
bool position_valid
bool velocity_valid

# Original PX4 sample timestamp in microseconds
uint64 sample_timestamp_us