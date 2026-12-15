set terminal pngcairo size 1600,900 enhanced font "Arial,14"
set output 'C:/Users/asus/Downloads/Kode_Python_Simulasi_Kipas_GNUPlot/kode_kipas_gnuplot/grafik/04_alpha_variasi_redaman.png'
set encoding utf8
set datafile commentschars "#"
set title "Variasi Redaman terhadap Percepatan Sudut" font "Arial,18"
set xlabel "Waktu, t (s)"
set ylabel "Percepatan sudut, alpha (rad/s^2)"
set grid
set border linewidth 1.2
set tics font "Arial,12"
set key outside right center
set arrow 1 from 10, graph 0 to 10, graph 1 nohead dt 2 lw 2 lc rgb "red"
set label 1 "Daya diputus (10 s)" at 10, graph 0.95 offset 1,0
plot 'C:/Users/asus/Downloads/Kode_Python_Simulasi_Kipas_GNUPlot/kode_kipas_gnuplot/hasil_eksperimen_rk4/redaman_1.50e-4.dat' using 1:3 with lines lw 2 title 'b = 1.50e-4 N.m.s/rad', \
     'C:/Users/asus/Downloads/Kode_Python_Simulasi_Kipas_GNUPlot/kode_kipas_gnuplot/hasil_eksperimen_rk4/redaman_3.00e-4.dat' using 1:3 with lines lw 2 title 'b = 3.00e-4 N.m.s/rad', \
     'C:/Users/asus/Downloads/Kode_Python_Simulasi_Kipas_GNUPlot/kode_kipas_gnuplot/hasil_eksperimen_rk4/redaman_4.50e-4.dat' using 1:3 with lines lw 2 title 'b = 4.50e-4 N.m.s/rad'
unset output
