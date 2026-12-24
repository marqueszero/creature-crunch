#!/bin/sh
# Python com as bibliotecas de requirements.txt, uma conta por processo (quem reparte é o CC_JUNTOS de cada script). PYTHON=programa usa outro.
export PYTHONDONTWRITEBYTECODE=1 NUMBA_NUM_THREADS="${NUMBA_NUM_THREADS:-4}" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
exec "${PYTHON:-python3}" "$@"
