import matplotlib
matplotlib.use('TkAgg')
import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import odeint

class ShipTurningSimulator:
    def __init__(self):
        # ship parameters (using Mariner ship as reference)
        self.L = 160.0  # ship length(m)
        self.B = 21.0   # ship beam(m)
        self.d = 8.0    # draft(m)
        self.Cb = 0.56  # block coefficient
        self.m = self.Cb * self.L * self.B * self.d * 1.025  # mass(tonnes)
        
        # nondimensionalization KT equation parameters
        self.K = 0.5     # turning index
        self.T = 1.0     # response index
        self.a = 0.4     # nonlinear coefficient
        
        # initial state
        self.u0 = 5.0 * 0.5144  # reduce initial speed to 10 knots(approximately 5.14 m/s)
        self.v0 = 0.0    # initial sway velocity(m/s)
        self.r0 = 0.0     # initial yaw rate(rad/s)
        self.psi0 = 0.0   # initial heading(rad)
        self.x0 = 0.0     # initial x position(m)
        self.y0 = 0.0    # initial y position(m)
        
        # simulation parameters
        self.dt = 0.1    # time step(s)
        self.t_max = 60  # maximum simulation time(s)
        
        # rudder actuator parameters
        self.max_rudder_angle = np.radians(35)  # maximum rudder angle(rad)
        self.rudder_rate = np.radians(2.5)      # rudder rate(rad/s)
        
    def get_rudder_angle(self, t):
        """rudder angle curve"""
        # rudder angle strategy: first 30 seconds gradually turn to the target rudder angle, then hold
        if t < 30.0:
            return min(self.max_rudder_angle, self.rudder_rate * t)
        else:
            return self.max_rudder_angle
    
    def kt_equation(self, state, t):
        """
        KT equation - differential equations describing ship turning motion
        state: [v, r, psi, x, y, u]
        t: time
        """
        v, r, psi, x, y, u = state
        
        # get current rudder angle
        delta = self.get_rudder_angle(t)
        
        # KT equation
        drdt = (self.K * delta - (1 + self.a * abs(r)) * r) / self.T
        
        # improved speed variation model
        # account for turning and rudder resistance
        speed_loss_due_turning = 0.02 * u * abs(r)  # speed loss due to turning
        speed_loss_due_rudder = 0.005 * u * delta**2  # speed loss due to rudder angle
        dudt = -speed_loss_due_turning - speed_loss_due_rudder
        
        # sway velocity change (improved model)
        dvdt = 0.15 * r * u - 0.25 * v
        
        # heading change
        dpsidt = r
        
        # position change
        dxdt = u * np.cos(psi) - v * np.sin(psi)
        dydt = u * np.sin(psi) + v * np.cos(psi)
        
        return [dvdt, drdt, dpsidt, dxdt, dydt, dudt]
    
    def simulate(self):
        """run simulation"""
        # time points
        t = np.arange(0, self.t_max, self.dt)
        
        # initial state
        state0 = [self.v0, self.r0, self.psi0, self.x0, self.y0, self.u0]
        
        # solve differential equations
        states = odeint(self.kt_equation, state0, t)
        
        # extract results
        v = states[:, 0]
        r = states[:, 1]
        psi = states[:, 2]
        x = states[:, 3]
        y = states[:, 4]
        u = states[:, 5]
        
        # calculate rudder angle variation
        delta = np.array([self.get_rudder_angle(time) for time in t])
        
        return t, x, y, psi, r, u, delta
    
    def plot_results(self, t, x, y, psi, r, u, delta):
        """plot results"""
        plt.figure(figsize=(15, 12))
        
        # 1. ship turning trajectory
        plt.subplot(3, 2, 1)
        plt.plot(x, y)
        plt.xlabel('East (m)')
        plt.ylabel('North (m)')
        plt.title('Ship Turning Trajectory')
        plt.grid(True)
        plt.axis('equal')
        
        # 2. yaw rate plot
        plt.subplot(3, 2, 2)
        plt.plot(t, np.degrees(r))
        plt.xlabel('Time (s)')
        plt.ylabel('Yaw rate (deg/s)')
        plt.title('Yaw Rate vs Time')
        plt.grid(True)
        
        # 3. heading variation plot
        plt.subplot(3, 2, 3)
        plt.plot(t, np.degrees(psi) % 360)
        plt.xlabel('Time (s)')
        plt.ylabel('Heading (deg)')
        plt.title('Heading vs Time')
        plt.grid(True)
        
        # 4. speed variation plot
        plt.subplot(3, 2, 4)
        plt.plot(t, u / 0.5144)  # convert to knots
        plt.xlabel('Time (s)')
        plt.ylabel('Speed (knots)')
        plt.title('Speed vs Time')
        plt.grid(True)
        
        # 5. rudder angle variation plot
        plt.subplot(3, 2, 5)
        plt.plot(t, np.degrees(delta))
        plt.xlabel('Time (s)')
        plt.ylabel('Rudder angle (deg)')
        plt.title('Rudder Angle vs Time')
        plt.grid(True)
        
        # 6. speed versus rudder angle
        plt.subplot(3, 2, 6)
        plt.plot(np.degrees(delta), u / 0.5144)
        plt.xlabel('Rudder angle (deg)')
        plt.ylabel('Speed (knots)')
        plt.title('Speed vs Rudder Angle')
        plt.grid(True)
        
        plt.tight_layout()
        # save the image to the current working directory, filename ship_simulation.png
        plt.savefig('ship_simulation.png')
        plt.show()
    
    def run_simulation(self):
        """run the full simulation and plot results"""
        t, x, y, psi, r, u, delta = self.simulate()
        self.plot_results(t, x, y, psi, r, u, delta)

if __name__ == "__main__":
    simulator = ShipTurningSimulator()
    simulator.run_simulation()