# -*- coding: utf-8 -*-
"""
Created on Tue May 13 21:28:01 2025

@author: Chen Pengfei
"""

import numpy as np
import matplotlib.pyplot as plt
from math import atan2, sin, cos, sqrt

# based on Abkowitz model ship turning simulation
# ship parameters are Mariner type cargo ship, scale ratio is 1:100

def main():
    # ship parameter configuration
    L = 160.93      # ship length(m)
    B = 23.17       # ship beam(m)
    d = 8.23        # draft(m)
    Cb = 0.559      # block coefficient
    m = 18442.8     # ship mass(t)
    xG = -2.11      # longitudinal center of gravity(m)
    Iz = 107.88e4   # about Z axis moment of inertia(t·m^2)

    # nondimensional parameters
    rho = 1.025     # seawater density(t/m^3)
    U0 = 7.72       # initial velocity(m/s)
    L_pp = L        # length between perpendiculars(m)
    mass = m        # mass(t)
    Volume = m/rho  # displaced volume(m^3)

    # nondimensionalization coefficient
    m_prime = mass / (0.5*rho*L_pp**3)
    Iz_prime = Iz / (0.5*rho*L_pp**5)
    xG_prime = xG / L_pp

    # Abkowitz model hydrodynamic derivatives
    # surge force coefficients
    X0 = -0.0075
    Xvv = 0.0030
    Xvr = -0.0002
    Xrr = 0.0003
    Xvvvv = 0.0001

    # sway force coefficients
    Yv = -0.0400
    Yr = 0.0022
    Yvvv = 0.0010
    Yvvr = -0.0028
    Yvrr = 0.0011
    Yrrr = -0.0008

    # yaw moment coefficients
    Nv = -0.0030
    Nr = -0.0022
    Nvvv = -0.0028
    Nvvr = 0.0015
    Nvrr = -0.0004
    Nrrr = 0.0008

    # simulation parameter configuration
    t_final = 500    # total simulation time(s)
    dt = 0.1         # time step(s)
    t = np.arange(0, t_final+dt, dt)  # time vector
    N = len(t)       # number of simulation steps

    # initial conditions
    u = np.ones(N) * U0   # surge velocity(m/s)
    v = np.zeros(N)       # sway velocity(m/s)
    r = np.zeros(N)       # yaw rate(rad/s)
    psi = np.zeros(N)     # heading angle(rad)
    x = np.zeros(N)       # longitudinal position(m)
    y = np.zeros(N)       # lateral position(m)

    # rudder angle settings(step input)
    delta = np.zeros(N)
    delta[50:] = np.radians(35)  # 35 degrees of rudder angle

    # main simulation loop
    for k in range(N-1):
        # current state
        U = sqrt(u[k]**2 + v[k]**2)  # total speed
        beta = atan2(-v[k], u[k])     # sideslip angle
        
        # nondimensional velocity
        v_prime = v[k]/U if U != 0 else 0
        r_prime = r[k]*L_pp/U if U != 0 else 0
        
        # calculate hydrodynamic force and moment(nondimensional)
        X = X0 + Xvv*v_prime**2 + Xvr*v_prime*r_prime + Xrr*r_prime**2 + Xvvvv*v_prime**4
        Y = (Yv*v_prime + Yr*r_prime + Yvvv*v_prime**3 + Yvvr*v_prime**2*r_prime + 
             Yvrr*v_prime*r_prime**2 + Yrrr*r_prime**3)
        N = (Nv*v_prime + Nr*r_prime + Nvvv*v_prime**3 + Nvvr*v_prime**2*r_prime + 
             Nvrr*v_prime*r_prime**2 + Nrrr*r_prime**3)
        
        # convert to dimensional values
        X = 0.5*rho*L_pp**2*U**2 * X
        Y = 0.5*rho*L_pp**2*U**2 * Y
        N = 0.5*rho*L_pp**3*U**2 * N
        
        # add rudder force
        delta_R = delta[k]  # current rudder angle
        Fx_R = 0
        Fy_R = 0.5*rho*L_pp*d*U**2 * (0.0032*delta_R + 0.00034*abs(v_prime)*delta_R - 0.00084*r_prime*delta_R)
        Mz_R = 0.5*rho*L_pp**2*d*U**2 * (-0.0011*delta_R - 0.000071*abs(v_prime)*delta_R + 0.00021*r_prime*delta_R)
        
        # total external force
        X_total = X + Fx_R
        Y_total = Y + Fy_R
        N_total = N + Mz_R
        
        # solve equations of motion(Euler method)
        u[k+1] = u[k] + dt*(X_total/mass + v[k]*r[k])
        v[k+1] = v[k] + dt*(Y_total/mass - u[k]*r[k])
        r[k+1] = r[k] + dt*(N_total/Iz - xG*(Y_total/mass - u[k]*r[k]))/Iz
        
        # update position and heading
        psi[k+1] = psi[k] + dt*r[k]
        x[k+1] = x[k] + dt*(u[k]*cos(psi[k]) - v[k]*sin(psi[k]))
        y[k+1] = y[k] + dt*(u[k]*sin(psi[k]) + v[k]*cos(psi[k]))

    # visualize results
    plt.figure(figsize=(12, 8))
    
    # rudder angle input
    plt.subplot(3, 1, 1)
    plt.plot(t, np.degrees(delta), 'b', linewidth=1.5)
    plt.ylabel('Rudder Angle (°)')
    plt.title('Rudder Input')
    plt.grid(True)

    # ship heading variation
    plt.subplot(3, 1, 2)
    plt.plot(t, np.degrees(psi), 'r', linewidth=1.5)
    plt.ylabel('Heading Angle (°)')
    plt.title('Ship Heading Angle')
    plt.grid(True)

    # ship yaw rate
    plt.subplot(3, 1, 3)
    plt.plot(t, np.degrees(r), 'g', linewidth=1.5)
    plt.xlabel('Time (s)')
    plt.ylabel('Yaw Rate (°/s)')
    plt.title('Ship Yaw Rate')
    plt.grid(True)

    plt.tight_layout()

    # ship turning trajectory
    plt.figure(figsize=(8, 8))
    plt.plot(x, y, 'b', linewidth=1.5)
    plt.axis('equal')
    plt.xlabel('Longitudinal Position (m)')
    plt.ylabel('Lateral Position (m)')
    plt.title('Ship Turning Trajectory')
    plt.grid(True)

    # ship surge velocity variation
    plt.figure(figsize=(8, 5))
    plt.plot(t, u, 'b', linewidth=1.5)
    plt.xlabel('Time (s)')
    plt.ylabel('Speed (m/s)')
    plt.title('Ship Longitudinal Speed')
    plt.grid(True)

    plt.show()
    
    # enhanced ship trajectory visualization
    plt.figure(figsize=(10, 10))
    
    # plot trajectory
    plt.plot(x, y, 'b-', linewidth=1.5, label='Ship Trajectory')
    
    # mark start and end points
    plt.plot(x[0], y[0], 'go', markersize=10, label='Start Point')
    plt.plot(x[-1], y[-1], 'ro', markersize=10, label='End Point')
    
    # modify this line, convert N convert to integer
    for k in range(0, int(N), 100):
        dx = 30 * cos(psi[k])
        dy = 30 * sin(psi[k])
        plt.arrow(x[k], y[k], dx, dy, 
                 head_width=15, head_length=20, fc='k', ec='k')
    
    # draw turning circle reference (fit the last 300 points)
    if N > 300:
        from scipy import optimize
        def circle_func(xy, xc, yc, R):
            return (xy[0]-xc)**2 + (xy[1]-yc)**2 - R**2
        
        xy = np.array([x[-300:], y[-300:]])
        xc, yc, R = optimize.leastsq(circle_func, [0, 0, 100], args=(xy))[0]
        circle = plt.Circle((xc, yc), R, color='r', fill=False, linestyle='--', label='Fitted Turning Circle')
        plt.gca().add_patch(circle)
        plt.text(xc, yc, f'R={abs(R):.1f}m', ha='center', va='center')
    
    plt.axis('equal')
    plt.xlabel('East Position (m)')
    plt.ylabel('North Position (m)')
    plt.title('Ship Turning Trajectory with Attitude Indicators\n(Rudder Angle: 35°)')
    plt.legend(loc='upper right')
    plt.grid(True)
    
    # add scale bar
    scale_length = 100  # 100 meter scale bar
    plt.plot([x[0], x[0]+scale_length], [y[0]-50, y[0]-50], 'k-', linewidth=2)
    plt.text(x[0]+scale_length/2, y[0]-70, f'{scale_length} m', ha='center')
    
    plt.show()

if __name__ == "__main__":
    main()