#!/bin/bash
# Rotulagem qz (REFTRAJ) de blocos num nó inteiro da batch (n09/n10/n11) — template: rqz_n09.sh (nó inteiro, 1 rank
# por CPU, 1 thread). Os blocos vêm na linha de comando (caminhos relativos ao dataset) e rodam em fila pelo
# roda_fila_rotulos.sh (mpirun novo por bloco, trava .lock, bloco com PROGRAM ENDED é pulado, filtra_relabel --resumo).
#   cd ~/prussian-blue/cubo/dataset
#   sbatch -w n11 -n 96 -J rot-P1 eventos/rotulos_batch.sh eventos/vacancia/P1/rotulos/j*
#SBATCH -N 1
#SBATCH --cpus-per-task=1
#SBATCH --output=%x_%j.out
#SBATCH --time=999:00:00
#SBATCH --mem=0
DS=$HOME/prussian-blue/cubo/dataset
N=${SLURM_NTASKS:-$(nproc)}
cd $DS
B=""; for b in "$@"; do B="$B $DS/$b"; done
CORES=0-$((N - 1)) BLOCOS="$B" bash $DS/roda_fila_rotulos.sh
