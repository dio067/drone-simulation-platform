def ned_to_enu(north, east, down):
    """Convert a vector from NED to ENU."""

    return east, north, -down


def enu_to_ned(east, north, up):
    """Convert a vector from ENU to NED."""

    return north, east, -up
