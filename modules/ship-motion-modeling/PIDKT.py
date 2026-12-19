import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import odeint

# simulation parameters
DT = 0.1            # simulation time step(s)
T_MAX = 500         # total simulation time(s)
t = np.arange(0, T_MAX+DT, DT)  # time series

# PID controller parameters
KP = 1.0
KI = 0.01
KD = 5.0

# target heading(deg)
TARGET_PSI = 30.0

# ship model parameters (from KT.py of ShipTurningSimulator)
L = 160.0           # ship length(m)
B = 21.0            # ship beam(m)
d = 8.0             # draft(m)
Cb = 0.56           # block coefficient
m = Cb * L * B * d * 1.025  # mass(tonnes)
K = 0.5             # turning index
T_ship = 1.0        # response index
a = 0.4             # nonlinear coefficient
max_rudder_angle = np.radians(35)  # maximum rudder angle(rad)
rudder_rate = np.radians(2.5)      # rudder rate(rad/s)

# initial state
psi = 0.0           # initial heading(rad)
r = 0.0             # initial yaw rate(rad/s)
delta = 0.0         # initial rudder angle(rad)
u = 5.0 * 0.5144    # initial speed(m/s, 10 knots)
v = 0.0             # initial sway velocity(m/s)
x = 0.0             # initial north position(m)
y = 0.0             # initial east position(m)

# data recording containers
log_psi = np.zeros_like(t)
log_delta = np.zeros_like(t)
log_x = np.zeros_like(t)
log_y = np.zeros_like(t)
log_u = np.zeros_like(t)

# controller state variables
integral = 0.0
prev_error = 0.0

def kt_equation(state, t, delta_cmd):
    """integrated KT equations of motion (includes PID output rudder angle command)"""
    v, r, psi, x, y, u = state

    # rudder angle and rate limits (from KT.py of get_rudder_angle logic)
    delta = np.clip(delta_cmd, -max_rudder_angle, max_rudder_angle)
    delta = np.clip(delta, delta - rudder_rate*DT, delta + rudder_rate*DT)

    # KT equation (from KT.py of kt_equation method)
    drdt = (K * delta - (1 + a * abs(r)) * r) / T_ship

    # improved speed variation model
    speed_loss_turning = 0.02 * u * abs(r)
    speed_loss_rudder = 0.005 * u * delta**2
    dudt = -speed_loss_turning - speed_loss_rudder

    # sway velocity change
    dvdt = 0.15 * r * u - 0.25 * v

    # heading change
    dpsidt = r

    # position change
    dxdt = u * np.cos(psi) - v * np.sin(psi)
    dydt = u * np.sin(psi) + v * np.cos(psi)

    return [dvdt, drdt, dpsidt, dxdt, dydt, dudt]   

# main simulation loop
for i in range(len(t)):
    # record current state
    log_psi[i] = np.degrees(psi)  # convert to degrees for logging
    log_delta[i] = np.degrees(delta)
    log_x[i] = x
    log_y[i] = y
    log_u[i] = u / 0.5144  # convert to knots for logging

    # calculate heading error (degrees)
    error = TARGET_PSI - np.degrees(psi)

    # PID calculate
    integral += error * DT
    derivative = (error - prev_error) / DT
    delta_cmd = KP*error + KI*integral + KD*derivative
    delta_cmd = np.radians(delta_cmd)  # convert to radians

    # solve KT equations of motion (use odeint integrate one step)
    state = [v, r, psi, x, y, u]
    new_state = odeint(kt_equation, state, [t[i], t[i]+DT], args=(delta_cmd,))[-1]
    v, r, psi, x, y, u = new_state

    prev_error = error

# visualization
plt.figure(figsize=(12, 8))

# rudder angle curve
plt.subplot(2,2,1)
plt.plot(t, log_delta, 'b', linewidth=1.5)
plt.xlabel('Time (s)')
plt.ylabel('Rudder Angle (deg)')
plt.title('Rudder Command')
plt.grid(True)
plt.xlim(0, T_MAX)

# heading response curve
plt.subplot(2,2,2)
plt.plot(t, log_psi, 'r', linewidth=1.5, label='Actual Heading')
plt.plot([0, T_MAX], [TARGET_PSI, TARGET_PSI], 'k--', label='Target')
plt.xlabel('Time (s)')
plt.ylabel('Heading (deg)')
plt.title('Heading Response')
plt.grid(True)
plt.legend(loc='lower right')
plt.xlim(0, T_MAX)

# ship trajectory
plt.subplot(2,2,(3,4))
plt.plot(log_y, log_x, linewidth=1.5)
plt.plot(0, 0, 'go', markersize=10, label='Start')
plt.plot(log_y[-1], log_x[-1], 'ro', markersize=10, label='End')
plt.xlabel('East Position (m)')
plt.ylabel('North Position (m)')
plt.title('Ship Trajectory')
plt.grid(True)
plt.axis('equal')
plt.legend()

plt.tight_layout()
plt.show()