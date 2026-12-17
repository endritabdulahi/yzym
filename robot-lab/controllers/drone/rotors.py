"""Cascaded position, attitude and angular-rate feedback for a 0.5 kg quad."""
from math import cos, sin, sqrt


def limit(x, bound):
    return max(-bound, min(bound, x))


def mix(target, position, speed, rpy, rates):
    roll, pitch, yaw = rpy
    wx, wy, wz = rates
    ax, ay, az = [limit(2.2*(goal-x) - 2.5*v, 2.0)
                  for goal, x, v in zip(target, position, speed)]
    roll_goal = (ax*sin(yaw) - ay*cos(yaw)) / 9.81
    pitch_goal = (ax*cos(yaw) + ay*sin(yaw)) / 9.81
    tx = 1.1*(roll_goal-roll) - 0.17*wx
    ty = 1.1*(pitch_goal-pitch) - 0.17*wy
    tz = -0.12*yaw - 0.062*wz
    lift = 0.5*(9.81+az) / max(0.75, cos(roll)*cos(pitch))
    # Body torques: y*F, -x*F and alternating rotor reaction torque.
    motors = []
    for x, y in [(1,1), (1,-1), (-1,-1), (-1,1)]:
        thrust = (lift + (y*tx-x*ty)/0.16 - x*y*tz/0.02)/4
        motors.append(sqrt(max(0, min(4.41, thrust))/0.0001))
    return motors
