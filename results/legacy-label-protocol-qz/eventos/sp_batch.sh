#!/bin/bash
# Um input do CP2K numa pasta, nó inteiro da batch, 1 rank/CPU, 1 thread (template rqz_n09.sh):
#   sbatch -w n11 -n 96 -J sp-if eventos/sp_batch.sh <pasta> <input.inp>
#SBATCH -N 1
#SBATCH --cpus-per-task=1
#SBATCH --output=%x_%j.out
#SBATCH --time=999:00:00
#SBATCH --mem=0
module purge
module load cp2k/2024.1-gcc-12.2.0-iy4ur5k
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 STACKSIZE=1G LIBXSMM_DEFAULT_QUANTIZATION=1
N=${SLURM_NTASKS:-$(nproc)}
cd $1 && mpirun -np $N --bind-to none --mca opal_set_max_sys_limits 1 --mca btl ^openib -x OMP_NUM_THREADS \
  cp2k.psmp -i $2 -o ${2%.inp}.out > mpi_${2%.inp}.log 2>&1
