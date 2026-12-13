"""lotoforensics : analyse statistique et rétro-ingénierie de l'historique du Loto FDJ.

Les variables ci-dessous limitent BLAS à un thread par processus : le moteur
Monte-Carlo parallélise déjà au niveau des processus, et la sur-souscription des
threads OpenBLAS multiplie sinon le temps de calcul par ~10.
"""
import os

for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

__version__ = "1.0.0"
