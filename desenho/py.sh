#!/bin/sh
# Use the packages in requirements.txt. CC_JUNTOS sets the process count per script. Set PYTHON to override the interpreter.
export PYTHONDONTWRITEBYTECODE=1 NUMBA_NUM_THREADS="${NUMBA_NUM_THREADS:-4}" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
exec "${PYTHON:-python3}" "$@"
