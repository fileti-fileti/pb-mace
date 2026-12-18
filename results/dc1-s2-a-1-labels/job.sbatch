#!/bin/bash
#SBATCH -J dc1-s2-a-1
#SBATCH -p EPYC_9734
#SBATCH -w n12
#SBATCH -N 1
#SBATCH -n 112
#SBATCH --cpus-per-task=1
#SBATCH --time=4-00:00:00
#SBATCH --output=slurm-%j.out
# Written by src/cp2k_label.py at commit 809aa1049fbc9e9085dca7c5136020f0d0e3aea1: one MPI rank per CPU, one thread,
# as the legacy eventos/sp_batch.sh (docs/label-protocol.md).
module purge
module load cp2k/2024.1-gcc-12.2.0-iy4ur5k
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 STACKSIZE=1G LIBXSMM_DEFAULT_QUANTIZATION=1
N=$SLURM_NTASKS
RUN=/home/eudes/pb-mace/runs/dc1-s2-a-1-labels
run_cp2k() {  # input output
  echo "[$(date '+%F %T')] $PWD $1 start"
  mpirun -np $N --bind-to none --mca opal_set_max_sys_limits 1 --mca btl ^openib \
    -x OMP_NUM_THREADS cp2k.psmp -i $1 -o $2 > mpi_${1%.inp}.log 2>&1
  rc=$?
  echo "[$(date '+%F %T')] $PWD $1 end rc=$rc"
  return $rc
}
ended() { grep -q 'PROGRAM ENDED' $1; }
cd $RUN/f043 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f044 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f045 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f046 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f047 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f048 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f049 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f050 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f051 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f052 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
cd $RUN/f053 && run_cp2k prep.inp prep.out && ended prep.out && run_cp2k relabel.inp relabel.out
echo "[$(date '+%F %T')] done"
