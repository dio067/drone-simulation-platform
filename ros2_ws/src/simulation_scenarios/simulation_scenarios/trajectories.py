import math


def straight(t, speed):
    return speed * t, 0.0


def circle(t, speed, radius):
    angle = speed * t / radius

    x = radius * math.sin(angle)
    y = radius * (1.0 - math.cos(angle))

    return x, y


def zigzag(t, speed, leg_length):
    distance = speed * t

    leg = int(distance // leg_length)
    progress = distance % leg_length

    x = distance / math.sqrt(2)

    if leg % 2 == 0:
        y = progress / math.sqrt(2)
    else:
        y = (leg_length - progress) / math.sqrt(2)

    return x, y


def sudden_turn(t, speed, turn_time):
    if t <= turn_time:
        return speed * t, 0.0

    return speed * turn_time, speed * (t - turn_time)
