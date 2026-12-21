"""Comparación anual de estrategias con la misma configuración de boosting."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

UMBRAL = 49


def predecir(pasado, prueba):
    assert pasado.index.max() < prueba.index.min()
    assert pasado.columns.equals(prueba.columns)
    assert not pasado.columns.str.lower().str.contains('nox').any()
    X = pasado.drop(columns='objetivo')
    y = pasado.objetivo
    futuro = prueba[X.columns]
    pred = pd.DataFrame({'Persistencia': futuro.NO2_lag_1})

    def ajustar(filas, horas):
        modelo = HistGradientBoostingRegressor(max_iter=100, early_stopping=False, random_state=42)
        modelo.fit(X.loc[filas], y.loc[filas])
        return modelo.predict(futuro.loc[horas])

    with threadpool_limits(limits=4):
        pred['Acumulativo'] = ajustar(X.index, futuro.index)
        for n in [1, 3, 5, 10]:
            inicio = prueba.index[0].year - n
            pred[f'Móvil {n} a'] = ajustar(X.index.year >= inicio, futuro.index)

        # Diciembre, enero y febrero forman el invierno.
        for temporada in range(4):
            filas = X.index.month % 12 // 3 == temporada
            horas = futuro.index.month % 12 // 3 == temporada
            pred.loc[horas, 'Estacional'] = ajustar(filas, horas)

    assert pred.notna().all().all()
    return pred


def evaluar(datos, pred):
    assert datos.index.equals(pred.index)
    y = datos.objetivo
    altas = y >= UMBRAL
    antes = datos.NO2_lag_1 < UMBRAL
    entradas = altas & antes
    filas = {}
    for nombre, p in pred.items():
        error = p - y
        alerta = p >= UMBRAL
        aciertos = (alerta & altas).sum()
        detectadas = (alerta & entradas).sum()
        filas[nombre] = {
            'MAE': error.abs().mean(),
            'RMSE': np.sqrt((error ** 2).mean()),
            'MAE altas': error[altas].abs().mean(),
            'Sensibilidad': aciertos / altas.sum(),
            'Precisión': aciertos / alerta.sum() if alerta.any() else np.nan,
            'F1': 2 * aciertos / (alerta.sum() + altas.sum()),
            'Inicios': detectadas,
            'Total inicios': entradas.sum(),
            'Falsos inicios': (antes & alerta & ~altas).sum(),
        }
    return pd.DataFrame.from_dict(filas, orient='index').rename_axis('Modelo')
