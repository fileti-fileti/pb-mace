#!/bin/bash
# Fila de blocos de rotulagem num conjunto de cores (56x1 = layout dos testes). Várias filas no mesmo nó pegam
# blocos da MESMA lista sem duplicar: cada bloco é reservado com mkdir .lock (atômico). Bloco com 'PROGRAM ENDED'
# é pulado; bloco interrompido é refeito do zero (parcial -> parcial_<data>/). Chamado por rotulos_n12.sh.
module purge
module load cp2k/2024.1-gcc-12.2.0-iy4ur5k
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 STACKSIZE=1G LIBXSMM_DEFAULT_QUANTIZATION=1
DS=$HOME/prussian-blue/cubo/dataset
n=$(( $(echo $CORES | cut -d- -f2) - $(echo $CORES | cut -d- -f1) + 1 ))
for b in $BLOCOS; do
  cd $b || continue
  grep -q "PROGRAM ENDED" relabel.out 2>/dev/null && continue
  mkdir .lock 2>/dev/null || continue
  if [ -f relabel.out ]; then p=parcial_$(date +%m%d%H%M); mkdir -p $p; mv relabel.out rqz-1.ener rqz-frc-1.xyz rqz-pos-1.xyz mpi.log $p/ 2>/dev/null; fi
  echo "[$(date '+%F %T')] ${b#$DS/} início ($(wc -l < indices.txt) frames, cores $CORES)"
  taskset -c $CORES mpirun -np $n --bind-to none --mca opal_set_max_sys_limits 1 --mca btl ^openib \
          -x OMP_NUM_THREADS cp2k.psmp -i relabel.inp -o relabel.out > mpi.log 2>&1
  echo "[$(date '+%F %T')] ${b#$DS/} fim rc=$? | desvio máx $(grep 'Electronic density on regular grids' relabel.out | awk '{v=$NF; a=(v<0)?-v:v; if(a>m)m=a} END{printf "%.2e", m+0}')"
  python3 $DS/filtra_relabel.py . --resumo
  rmdir .lock
done
echo "[$(date '+%F %T')] fila $CORES sem blocos livres"
