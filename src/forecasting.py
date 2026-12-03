"""Compatibilidad hacia atrás: re-exporta desde epm_ice.pipeline.forecasting."""
from epm_ice.pipeline.forecasting import (  # noqa: F401
    calcular_estacionalidad_y_correlaciones,
    evaluar_modelo_predictivo,
)
