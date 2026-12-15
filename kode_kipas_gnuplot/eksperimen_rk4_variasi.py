#!/usr/bin/env python3
"""Reproducible RK4 scenario study for the illustrative fan-rotation model.

This is a NEW implementation. It does not reconstruct the untraceable
historical file simulasi_omega_rk4.dat.
Run: python eksperimen_rk4_variasi.py
Optional output folder: python eksperimen_rk4_variasi.py --out hasil
Requires: Python 3 standard library only for simulation and CSV/DAT output.
"""
from __future__ import annotations
import argparse, csv, math
from pathlib import Path

# All values are illustrative assumptions transcribed from the paper.
# They are NOT measured or validated properties of a particular fan.
BASE = {
    "I": 2.50e-3,       # kg m^2
    "omega_s": 157.08,  # rad/s
    "tau_c": 2.00e-3,   # N m
    "b": 1.50e-4,       # N m s/rad
    "c_d": 4.00e-6,     # N m s^2/rad^2
    "tau_0": 0.14,      # N m
}
T_POWER_OFF = 10.0
DT = 0.001       # RK4 integration step (s)
EXPORT_DT = 0.01 # regular output interval (s)
T_MAX = 60.0

SCENARIOS = [
    ("torsi_0.08", "Variasi torsi", {"tau_0": 0.08}),
    ("torsi_0.14", "Variasi torsi", {"tau_0": 0.14}),
    ("torsi_0.20", "Variasi torsi", {"tau_0": 0.20}),
    ("redaman_1.50e-4", "Variasi redaman", {"b": 1.50e-4}),
    ("redaman_3.00e-4", "Variasi redaman", {"b": 3.00e-4}),
    ("redaman_4.50e-4", "Variasi redaman", {"b": 4.50e-4}),
]

def alpha(w: float, u: float, p: dict) -> float:
    motor = p["tau_0"] * (1.0 - w / p["omega_s"]) * u
    resist = p["tau_c"] + p["b"]*w + p["c_d"]*w*w
    return (motor - resist) / p["I"]

def rk4_step(w: float, h: float, u: float, p: dict) -> float:
    k1 = alpha(w, u, p)
    k2 = alpha(w + 0.5*h*k1, u, p)
    k3 = alpha(w + 0.5*h*k2, u, p)
    k4 = alpha(w + h*k3, u, p)
    return w + h*(k1 + 2*k2 + 2*k3 + k4)/6.0

def equilibrium_root(p: dict) -> float:
    # c_d*w^2 + (b + tau_0/omega_s)*w + (tau_c - tau_0) = 0
    a = p["c_d"]
    bb = p["b"] + p["tau_0"]/p["omega_s"]
    c = p["tau_c"] - p["tau_0"]
    disc = bb*bb - 4*a*c
    if disc < 0:
        raise ValueError("No real equilibrium root.")
    # Positive physical root; stable expression for this parameter range.
    return (-bb + math.sqrt(disc))/(2*a)

def coastdown_integral(p: dict, w0: float) -> float:
    """I * integral_0^w0 dw/(tau_c + b*w + c_d*w^2), evaluated analytically."""
    a, b, c = p["c_d"], p["b"], p["tau_c"]
    disc = b*b - 4*a*c
    if abs(disc) < 1e-24:
        # Integral of 1/[a(w + b/(2a))^2].
        return p["I"] * (2.0/a) * (1.0/(b/(2*a)) - 1.0/(w0+b/(2*a))) / 2.0
    if disc < 0:
        q = math.sqrt(-disc)
        def primitive(w):
            return 2.0/q * math.atan((2*a*w+b)/q)
        return p["I"] * (primitive(w0)-primitive(0.0))
    q = math.sqrt(disc)
    def primitive(w):
        x = 2*a*w+b
        return math.log(abs((x-q)/(x+q))) / q
    return p["I"] * (primitive(w0)-primitive(0.0))

def crossing_fraction(w: float, h: float, p: dict) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo+hi)/2
        if rk4_step(w, h*mid, 0.0, p) > 0:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2

def simulate(name: str, group: str, overrides: dict, outdir: Path) -> dict:
    p = BASE.copy()
    p.update(overrides)
    stride = round(EXPORT_DT/DT)
    assert math.isclose(stride*DT, EXPORT_DT, abs_tol=1e-14)
    assert math.isclose(round(T_POWER_OFF/DT)*DT, T_POWER_OFF, abs_tol=1e-14)

    t, w = 0.0, 0.0
    rows = [(t, w, alpha(w, 1.0, p))]
    next_export = EXPORT_DT
    steps = 0
    stop_t = None

    while t < T_MAX:
        u = 1.0 if t < T_POWER_OFF - 1e-12 else 0.0
        h = DT
        wn = rk4_step(w, h, u, p)
        steps += 1

        if u == 0.0 and w > 0.0 and wn <= 0.0:
            frac = crossing_fraction(w, h, p)
            stop_t = t + frac*h
            while next_export < stop_t - 1e-12:
                ws = rk4_step(w, next_export-t, 0.0, p)
                rows.append((next_export, ws, alpha(ws, 0.0, p)))
                next_export += EXPORT_DT
            rows.append((stop_t, 0.0, 0.0))
            break

        tn = t+h
        while next_export <= tn + 1e-12:
            ws = rk4_step(w, next_export-t, u, p)
            us = 0.0 if next_export >= T_POWER_OFF-1e-12 else 1.0
            rows.append((next_export, ws, alpha(ws, us, p)))
            next_export += EXPORT_DT
        t, w = tn, wn

    if stop_t is None:
        raise RuntimeError(f"No stop event found for {name}")

    w10 = next(row[1] for row in rows if abs(row[0]-T_POWER_OFF) < 1e-10)
    root = equilibrium_root(p)
    coast_num = stop_t - T_POWER_OFF
    coast_ref = coastdown_integral(p, w10)
    a0 = alpha(0.0, 1.0, p)

    dat = outdir / f"{name}.dat"
    with dat.open("w", encoding="utf-8", newline="\n") as f:
        f.write("# NEW RK4 scenario data; not historical/untraced data\n")
        f.write(f"# scenario={name}; group={group}\n")
        f.write("# columns: t_s omega_rad_s alpha_rad_s2\n")
        f.write(f"# RK4_dt_s={DT:.6f}; export_interval_s={EXPORT_DT:.6f}; power_off_s={T_POWER_OFF:.6f}\n")
        f.write("# all parameters are illustrative assumptions, not measured fan properties\n")
        for ti, wi, ai in rows:
            f.write(f"{ti:.9f} {wi:.12f} {ai:.12f}\n")

    return {
        "scenario": name, "group": group,
        "I_kg_m2": p["I"], "omega_s_rad_s": p["omega_s"],
        "tau_c_Nm": p["tau_c"], "b_Nm_s_rad": p["b"],
        "c_d_Nm_s2_rad2": p["c_d"], "tau_0_Nm": p["tau_0"],
        "omega_equilibrium_analytic_rad_s": root,
        "omega_RK4_at_10s_rad_s": w10,
        "absolute_error_vs_root_rad_s": abs(w10-root),
        "relative_error_vs_root_percent": abs(w10-root)/root*100,
        "alpha_initial_rad_s2": a0,
        "alpha_right_after_poweroff_rad_s2": alpha(w10, 0.0, p),
        "coastdown_RK4_s": coast_num,
        "coastdown_integral_reference_s": coast_ref,
        "absolute_stop_time_s": stop_t,
        "RK4_steps": steps, "export_rows_including_event": len(rows),
        "data_file": dat.name,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("hasil_eksperimen_rk4"))
    args = parser.parse_args()
    outdir = args.out
    outdir.mkdir(parents=True, exist_ok=True)
    results = [simulate(n, g, ov, outdir) for n,g,ov in SCENARIOS]
    summary = outdir / "ringkasan_verifikasi.csv"
    with summary.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    print(f"Output folder: {outdir.resolve()}")
    print(f"RK4 step = {DT} s; regular export interval = {EXPORT_DT} s")
    for r in results:
        print(
            f'{r["scenario"]}: root={r["omega_equilibrium_analytic_rad_s"]:.9f}, '
            f'RK4@10s={r["omega_RK4_at_10s_rad_s"]:.9f}, '
            f'error={r["absolute_error_vs_root_rad_s"]:.9f} rad/s, '
            f'alpha0={r["alpha_initial_rad_s2"]:.6f}, '
            f'coast={r["coastdown_RK4_s"]:.6f} s'
        )
    print(f"Summary: {summary}")

if __name__ == "__main__":
    main()
