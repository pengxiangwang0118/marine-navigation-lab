from turtle import Turtle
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

# turning experiment parameters
turning_test = True  # whether to run the turning experiment
test_start_time = 10 # turning experiment start time(s)
test_rudder_angle = 15 # turning experiment rudder angle(deg)

# data recording containers
log_psi = np.zeros_like(t)
log_delta = np.zeros_like(t)
log_x = np.zeros_like(t)
log_y = np.zeros_like(t)
log_r = np.zeros_like(t)  # record yaw rate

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
    log_r[i] = r
    
    # turning experiment logic
    if turning_test and t[i] >= test_start_time:
        delta_cmd = test_rudder_angle  # fixed rudder angle
    else:
        # normal PID control logic
        error = target_psi - psi
        integral += error * dt
        derivative = (error - prev_error) / dt
        delta_cmd = Kp*error + Ki*integral + Kd*derivative
        prev_error = error
    
    # rudder angle limits
    delta_cmd = np.clip(delta_cmd, -35, 35)
    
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
plt.figure(figsize=(14, 10))

# rudder angle curve
plt.subplot(3,2,1)
plt.plot(t, log_delta, 'b', linewidth=1.5)
if turning_test:
    plt.axvline(x=test_start_time, color='r', linestyle='--', label='Test Start')
plt.xlabel('Time (s)')
plt.ylabel('Rudder Angle (deg)')
plt.title('Rudder Command')
plt.grid(True)
plt.xlim(0, T)
if turning_test:
    plt.legend()

# heading response curve
plt.subplot(3,2,2)
plt.plot(t, log_psi, 'r', linewidth=1.5, label='Actual Heading')
if not turning_test:
    plt.plot([0, T], [target_psi, target_psi], 'k--', label='Target')
plt.xlabel('Time (s)')
plt.ylabel('Heading (deg)')
plt.title('Heading Response')
plt.grid(True)
plt.legend(loc='lower right')
plt.xlim(0, T)

# yaw rate curve
plt.subplot(3,2,3)
plt.plot(t, log_r, 'g', linewidth=1.5)
if turning_test:
    plt.axvline(x=test_start_time, color='r', linestyle='--', label='Test Start')
plt.xlabel('Time (s)')
plt.ylabel('Yaw Rate (deg/s)')
plt.title('Yaw Rate Response')
plt.grid(True)
plt.xlim(0, T)

# ship trajectory
plt.subplot(3,2,(4,6))
plt.plot(log_y, log_x, linewidth=1.5)
plt.plot(0, 0, 'go', markersize=10, label='Start')        # start point
plt.plot(log_y[-1], log_x[-1], 'ro', markersize=10, label='End')  # end point

if turning_test:
    # calculate turning characteristics
    test_start_idx = int(test_start_time/dt)
    max_r = np.max(log_r[test_start_idx:])
    steady_r = np.mean(log_r[int(test_start_time/dt)+100:])  # steady-state yaw rate
    
    # mark turning diameter
    idx_180 = np.where(log_psi[test_start_idx:] >= 180)[0]
    if len(idx_180) > 0:
        idx_180 = idx_180[0] + test_start_idx
        diameter = 2*(log_y[idx_180] - log_y[test_start_idx])
        plt.plot([log_y[test_start_idx], log_y[idx_180]], 
                 [log_x[test_start_idx], log_x[idx_180]], 'm--')
        plt.text(log_y[test_start_idx], log_x[test_start_idx]+50,
                f'Diameter: {abs(diameter):.1f}m', color='m')
    
    plt.text(log_y[-1], log_x[-1], 
             f'Steady yaw rate: {steady_r:.2f} deg/s', ha='right')

plt.xlabel('East Position (m)')
plt.ylabel('North Position (m)')
plt.title('Ship Trajectory' + (' (Turning Circle Test)' if turning_test else ''))
plt.grid(True)
plt.axis('equal')
plt.legend()

plt.tight_layout()
plt.show()

# print turning experiment results to the console
if turning_test:
    print("\n=== Turning Circle Test Results ===")
    print(f"Test rudder angle: {test_rudder_angle} deg")
    print(f"Maximum yaw rate: {max_r:.2f} deg/s")
    print(f"Steady-state yaw rate: {steady_r:.2f} deg/s")
    if 'diameter' in locals():
        print(f"Tactical diameter: {abs(diameter):.1f} m")
    print("Advance and transfer can be measured from the plot")