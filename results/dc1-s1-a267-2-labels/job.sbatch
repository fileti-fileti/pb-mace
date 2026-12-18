#!/bin/bash
#SBATCH -J dc1-s1-a267-2
#SBATCH -p EPYC_9734
#SBATCH -w n12
#SBATCH -N 1
#SBATCH -n 112
#SBATCH --cpus-per-task=1
#SBATCH --time=4-00:00:00
#SBATCH --output=slurm-%j.out
# Written by src/cp2k_label.py at commit b1df6e22c1b5cec41219e2855d57ee2a34c3c247: one MPI rank per CPU, one thread,
# as the legacy eventos/sp_batch.sh (docs/label-protocol.md).
module purge
module load cp2k/2024.1-gcc-12.2.0-iy4ur5k
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 STACKSIZE=1G LIBXSMM_DEFAULT_QUANTIZATION=1
N=$SLURM_NTASKS
RUN=/home/eudes/pb-mace/runs/dc1-s1-a267-2-labels
run_cp2k() {  # input output
  echo "[$(date '+%F %T')] $PWD $1 start"
  mpirun -np $N --bind-to none --mca opal_set_max_sys_limits 1 --mca btl ^openib \
    -x OMP_NUM_THREADS cp2k.psmp -i $1 -o $2 > mpi_${1%.inp}.log 2>&1
  rc=$?
  echo "[$(date '+%F %T')] $PWD $1 end rc=$rc"
  return $rc
}
ended() { grep -q 'PROGRAM ENDED' $1; }
cd $RUN/a2-01 && run_cp2k relabel.inp relabel.out
cd $RUN/a2-02 && run_cp2k relabel.inp relabel.out
cd $RUN/a2-03 && run_cp2k relabel.inp relabel.out
echo "[$(date '+%F %T')] done"
