import numpy as np
import matplotlib.pyplot as plt

# simulation parameters
dt = 0.1            # simulation time step(s)
T = 500             # total simulation time(s)
t = np.arange(0, T+dt, dt)  # time series

# ship model parameters (Nomoto model)
K = 0.5             # turning index
T_ship = 50         # response time constant

# PID controller parameters
Kp = 1.0
Ki = 0.01
Kd = 5.0

# initial state
psi = 0.0           # initial heading(deg)
r = 0.0             # initial yaw rate(deg/s)
delta = 0.0         # initial rudder angle(deg)
target_psi = 30.0   # target heading(deg)

# ship motion parameters
u = 5.0             # ship speed(m/s)
x = 0.0             # initial north position(m)
y = 0.0             # initial east position(m)

# data recording containers
log_psi = np.zeros_like(t)
log_delta = np.zeros_like(t)
log_x = np.zeros_like(t)
log_y = np.zeros_like(t)

# controller state variables
integral = 0.0
prev_error = 0.0

# main simulation loop
for i in range(len(t)):
    # record current state
    log_psi[i] = psi
    log_delta[i] = delta
    log_x[i] = x
    log_y[i] = y
    
    # calculate heading error
    error = target_psi - psi
    
    # PID calculate
    integral += error * dt
    derivative = (error - prev_error) / dt
    
    # calculate rudder angle command
    delta_cmd = Kp*error + Ki*integral + Kd*derivative
    delta_cmd = np.clip(delta_cmd, -35, 35)  # rudder angle limits
    
    prev_error = error
    
    # ship motion model (Nomoto first-order equation)
    dr = (K * delta - r) / T_ship
    r += dr * dt
    psi += r * dt


    # rudder actuator dynamics (first-order lag)
    tau_rudder = 2.5
    d_delta = (delta_cmd - delta) / tau_rudder
    delta += d_delta * dt
    
    # update ship position (north-east coordinate system)
    x += u * np.cos(np.deg2rad(psi)) * dt  # north position
    y += u * np.sin(np.deg2rad(psi)) * dt  # east position

# visualization
plt.figure(figsize=(12, 8))

# rudder angle curve
plt.subplot(2,2,1)
plt.plot(t, log_delta, 'b', linewidth=1.5)
plt.xlabel('Time (s)')
plt.ylabel('Rudder Angle (deg)')
plt.title('Rudder Command')
plt.grid(True)
plt.xlim(0, T)

# heading response curve
plt.subplot(2,2,2)
plt.plot(t, log_psi, 'r', linewidth=1.5, label='Actual Heading')
plt.plot([0, T], [target_psi, target_psi], 'k--', label='Target')
plt.xlabel('Time (s)')
plt.ylabel('Heading (deg)')
plt.title('Heading Response')
plt.grid(True)
plt.legend(loc='lower right')
plt.xlim(0, T)

# ship trajectory
plt.subplot(2,2,(3,4))
plt.plot(log_y, log_x, linewidth=1.5)
plt.plot(0, 0, 'go', markersize=10, label='Start')        # start point
plt.plot(log_y[-1], log_x[-1], 'ro', markersize=10, label='End')  # end point
plt.xlabel('East Position (m)')
plt.ylabel('North Position (m)')
plt.title('Ship Trajectory')
plt.grid(True)
plt.axis('equal')
plt.legend()

plt.tight_layout()
plt.show()