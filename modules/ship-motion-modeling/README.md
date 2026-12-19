# Ship Motion Modeling

Classical ship maneuvering models and heading control simulations in Python and MATLAB/Simulink.

## Structure

- `KT.py`: First-order Nomoto (KT) turning maneuver simulation.
- `MMG.py`: Maneuvering Modeling Group (MMG) 3-DOF hydrodynamic model.
- `PIDKT.py`: PID heading controller coupled with the KT model.
- `PID_course.py`: PID course-keeping controller.
- `test.py`: Turning circle simulation script.
- `test0615.py`: Abkowitz nonlinear maneuvering model simulation.
- `fuzzycontroller.m`: MATLAB fuzzy heading controller.
- `sllookuptable.slx`: Simulink lookup-table model (sync binary via local `git`).
- `docs/images/`: Canonical simulation figures (duplicate root PNGs removed).

## Models

- **KT (Nomoto):** $T\ddot{\psi} + \dot{\psi} = K\delta$
- **MMG:** Coupled surge/sway/yaw dynamics ($u, v, r$)
- **Abkowitz:** Nonlinear Taylor-series hydrodynamic expansion
- **PID Controller:** $\delta = K_p e + K_i \int e \, dt + K_d \frac{de}{dt}$

## Quick Start

```bash
pip install numpy matplotlib scipy
python KT.py
python MMG.py
python PIDKT.py
```

## License

MIT License (migrated from `pengxiangwang0118/ship-motion-modeling`, excluding `.idea/`, `slprj/`, and `*.slxc`).
