"""
Modelo predictivo de consumo diario (Ridge Regression en NumPy) con validación temporal
(backtest últimos 30 días) y análisis de correlaciones/estacionalidad.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _ridge_fit_predict(
    X_train: np.ndarray, y_train: np.ndarray, X_test: np.ndarray, alpha: float = 1.0
) -> np.ndarray:
    ones_tr = np.ones((len(X_train), 1))
    ones_te = np.ones((len(X_test), 1))
    Xt = np.hstack([ones_tr, X_train])
    Xte = np.hstack([ones_te, X_test])
    reg = np.eye(Xt.shape[1]) * alpha
    reg[0, 0] = 0.0
    w = np.linalg.solve(Xt.T @ Xt + reg, Xt.T @ y_train)
    return np.maximum(0.0, Xte @ w)


def evaluar_modelo_predictivo(
    consumos: pd.DataFrame, dias_test: int = 30, retornar_detalle: bool = False
) -> tuple:
    """Entrena y valida un modelo Ridge temporal por hogar (split real últimos N días)."""
    diario = (
        consumos.groupby(["id_service", "date_only"])["cons"]
        .sum()
        .reset_index()
        .sort_values(["id_service", "date_only"])
    )
    diario["dt"] = pd.to_datetime(diario["date_only"])
    diario["dow"] = diario["dt"].dt.dayofweek
    diario["is_wknd"] = (diario["dow"] >= 5).astype(float)
    diario["month"] = diario["dt"].dt.month
    diario["sin_m"] = np.sin(2 * np.pi * diario["month"] / 12.0)
    diario["cos_m"] = np.cos(2 * np.pi * diario["month"] / 12.0)

    resultados: list[dict] = []
    detalles: list[dict] = []
    sum_abs_err_global = 0.0
    sum_real_global = 0.0

    for hid, grp in diario.groupby("id_service"):
        g = grp.copy().reset_index(drop=True)
        g["lag_1"] = g["cons"].shift(1)
        g["lag_7"] = g["cons"].shift(7)
        g["ma_7"] = g["cons"].shift(1).rolling(7).mean()
        g = g.dropna().reset_index(drop=True)

        if len(g) <= dias_test + 14:
            continue

        split = len(g) - dias_test
        feat_cols = ["lag_1", "lag_7", "ma_7", "is_wknd", "sin_m", "cos_m"]
        X_tr = g.iloc[:split][feat_cols].to_numpy(dtype=float)
        y_tr = g.iloc[:split]["cons"].to_numpy(dtype=float)
        X_te = g.iloc[split:][feat_cols].to_numpy(dtype=float)
        y_te = g.iloc[split:]["cons"].to_numpy(dtype=float)
        fechas_te = g.iloc[split:]["date_only"].astype(str).tolist()

        mu = X_tr.mean(axis=0)
        sd = np.where(X_tr.std(axis=0) == 0, 1.0, X_tr.std(axis=0))
        y_pred = _ridge_fit_predict((X_tr - mu) / sd, y_tr, (X_te - mu) / sd, alpha=5.0)

        abs_err = np.abs(y_te - y_pred)
        mae = float(np.mean(abs_err))
        rmse = float(np.sqrt(np.mean((y_te - y_pred) ** 2)))
        wape = float(abs_err.sum() / y_te.sum() * 100) if y_te.sum() > 0 else 0.0
        mask_nz = y_te > 0.1
        mape = (
            float(np.mean(np.abs((y_te[mask_nz] - y_pred[mask_nz]) / y_te[mask_nz])) * 100)
            if mask_nz.any()
            else 0.0
        )

        sum_abs_err_global += float(abs_err.sum())
        sum_real_global += float(y_te.sum())

        for f_str, yr, yp in zip(fechas_te, y_te, y_pred):
            detalles.append(
                {
                    "id_service": str(hid),
                    "date": f_str,
                    "real_kwh": round(float(yr), 3),
                    "pred_kwh": round(float(yp), 3),
                }
            )

        resultados.append(
            {
                "id_service": str(hid),
                "real_30d_prom_kwh": round(float(y_te.mean()), 2),
                "pred_30d_prom_kwh": round(float(y_pred.mean()), 2),
                "mae_kwh_dia": round(mae, 3),
                "rmse_kwh_dia": round(rmse, 3),
                "wape_pct": round(wape, 1),
                "mape_pct": round(mape, 1),
            }
        )

    res_df = pd.DataFrame(
        resultados,
        columns=[
            "id_service",
            "real_30d_prom_kwh",
            "pred_30d_prom_kwh",
            "mae_kwh_dia",
            "rmse_kwh_dia",
            "wape_pct",
            "mape_pct",
        ],
    )
    det_df = pd.DataFrame(detalles, columns=["id_service", "date", "real_kwh", "pred_kwh"])
    wape_global = round(sum_abs_err_global / sum_real_global * 100, 1) if sum_real_global > 0 else 0.0
    resumen = {
        "modelo": "Ridge Regression Temporal (lags 1d/7d, media móvil 7d, fin de semana, estacionalidad)",
        "ventana_test_dias": dias_test,
        "mae_promedio_kwh_dia": round(float(res_df["mae_kwh_dia"].mean()), 3) if len(res_df) else 0.0,
        "rmse_promedio_kwh_dia": round(float(res_df["rmse_kwh_dia"].mean()), 3) if len(res_df) else 0.0,
        "wape_global_pct": wape_global,
        "mape_promedio_pct": round(float(res_df["mape_pct"].mean()), 1) if len(res_df) else 0.0,
    }
    if retornar_detalle:
        return res_df, resumen, det_df
    return res_df, resumen


def calcular_estacionalidad_y_correlaciones(
    consumos: pd.DataFrame, ice_df: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula la evolución mensual de consumo y la matriz de correlaciones del ICE."""
    mensual = (
        consumos.groupby(["month", "id_service", "date_only"])["cons"]
        .sum()
        .reset_index()
        .groupby("month")
        .agg(cons_diario_prom_hogar=("cons", "mean"), hogares_activos=("id_service", "nunique"))
        .reset_index()
        .sort_values("month")
    )
    mensual["cons_diario_prom_hogar"] = mensual["cons_diario_prom_hogar"].round(2)

    corr_cols = [
        "ICE",
        "cons_diario_prom",
        "carga_base_pct",
        "pct_punta",
        "ratio_reactiva_cons",
        "max_dias_mora",
        "score_salud_pago",
    ]
    corr_mat = ice_df[corr_cols].corr().round(3)
    return mensual, corr_mat
