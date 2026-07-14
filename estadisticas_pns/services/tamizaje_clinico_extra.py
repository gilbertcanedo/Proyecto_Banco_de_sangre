"""Tamizaje Clinico Extramural - thin wrapper over tamizaje_clinico."""
from .tamizaje_clinico import calcular as _calcular


def calcular(fecha_inicio, fecha_fin):
    return _calcular(fecha_inicio, fecha_fin, intramural=False)
