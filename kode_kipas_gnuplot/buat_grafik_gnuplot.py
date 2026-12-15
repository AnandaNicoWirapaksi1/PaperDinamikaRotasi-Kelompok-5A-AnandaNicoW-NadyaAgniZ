#!/usr/bin/env python3
"""Membuat empat grafik simulasi kipas menggunakan GNUPlot.

Jalankan setelah eksperimen_rk4_variasi.py:
    python eksperimen_rk4_variasi.py
    python buat_grafik_gnuplot.py

Tidak menggunakan Matplotlib. Python hanya menulis dan menjalankan
script GNUPlot (.gp). GNUPlot harus sudah terpasang dan tersedia di PATH.
"""
from pathlib import Path
import shutil
import subprocess

DATA_DIR = Path("hasil_eksperimen_rk4")
OUTPUT_DIR = Path("grafik")

TORQUE = [
    ("torsi_0.08.dat", "Torsi = 0.08 N.m"),
    ("torsi_0.14.dat", "Torsi = 0.14 N.m"),
    ("torsi_0.20.dat", "Torsi = 0.20 N.m"),
]

DAMPING = [
    ("redaman_1.50e-4.dat", "b = 1.50e-4 N.m.s/rad"),
    ("redaman_3.00e-4.dat", "b = 3.00e-4 N.m.s/rad"),
    ("redaman_4.50e-4.dat", "b = 4.50e-4 N.m.s/rad"),
]


def gp_quote(path: Path) -> str:
    """Menghasilkan path absolut yang aman untuk string GNUPlot."""
    value = str(path.resolve()).replace("\\", "/")
    return value.replace("'", "\\'")


def create_script(script_name, title, ylabel, datasets, column, image_name):
    image_path = gp_quote(OUTPUT_DIR / image_name)

    lines = [
        'set terminal pngcairo size 1600,900 enhanced font "Arial,14"',
        f"set output '{image_path}'",
        'set encoding utf8',
        'set datafile commentschars "#"',
        f'set title "{title}" font "Arial,18"',
        'set xlabel "Waktu, t (s)"',
        f'set ylabel "{ylabel}"',
        'set grid',
        'set border linewidth 1.2',
        'set tics font "Arial,12"',
        'set key outside right center',
        'set arrow 1 from 10, graph 0 to 10, graph 1 nohead dt 2 lw 2 lc rgb "red"',
        'set label 1 "Daya diputus (10 s)" at 10, graph 0.95 offset 1,0',
    ]

    plot_items = []
    for data_name, label in datasets:
        data_path = gp_quote(DATA_DIR / data_name)
        plot_items.append(
            f"'{data_path}' using 1:{column} with lines lw 2 title '{label}'"
        )

    lines.append("plot " + ", \\\n     ".join(plot_items))
    lines.append("unset output")

    script_path = OUTPUT_DIR / script_name
    script_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return script_path


def main():
    gnuplot = shutil.which("gnuplot")
    if gnuplot is None:
        raise SystemExit(
            "GNUPlot tidak ditemukan. Instal GNUPlot dan pastikan perintah "
            "'gnuplot' dapat dijalankan dari terminal."
        )

    if not DATA_DIR.is_dir():
        raise SystemExit(
            f"Folder data '{DATA_DIR}' tidak ditemukan. Jalankan "
            "eksperimen_rk4_variasi.py terlebih dahulu."
        )

    required = [name for name, _ in TORQUE + DAMPING]
    missing = [name for name in required if not (DATA_DIR / name).is_file()]
    if missing:
        raise SystemExit("Data belum lengkap: " + ", ".join(missing))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    jobs = [
        ("01_omega_torsi.gp", "Variasi Torsi Motor terhadap Kecepatan Sudut",
         "Kecepatan sudut, omega (rad/s)", TORQUE, 2,
         "01_omega_variasi_torsi.png"),
        ("02_omega_redaman.gp", "Variasi Redaman terhadap Kecepatan Sudut",
         "Kecepatan sudut, omega (rad/s)", DAMPING, 2,
         "02_omega_variasi_redaman.png"),
        ("03_alpha_torsi.gp", "Variasi Torsi Motor terhadap Percepatan Sudut",
         "Percepatan sudut, alpha (rad/s^2)", TORQUE, 3,
         "03_alpha_variasi_torsi.png"),
        ("04_alpha_redaman.gp", "Variasi Redaman terhadap Percepatan Sudut",
         "Percepatan sudut, alpha (rad/s^2)", DAMPING, 3,
         "04_alpha_variasi_redaman.png"),
    ]

    for job in jobs:
        script = create_script(*job)
        print(f"Membuat grafik: {job[-1]}")
        subprocess.run([gnuplot, str(script.resolve())], check=True)

    print(f"Selesai. Grafik dan script .gp tersimpan di: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
