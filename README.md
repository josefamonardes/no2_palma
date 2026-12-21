# Predicción de NO₂ a una hora en Foners, Palma

¿Cuánto histórico necesita un modelo para predecir la concentración de dióxido de nitrógeno de la próxima hora? ¿Le ayuda conocer los niveles de otros gases?

Con datos horarios de 2002 a noviembre de 2026, comparé seis estrategias de entrenamiento de Gradient Boosting. En las 7.678 horas evaluables de 2026, el modelo multivariante acumulativo **redujo el error absoluto medio un 16,5 %** frente a repetir la última medición. Sin embargo, **solo anticipó 12 de 93 inicios de episodio**.

[Validación temporal](multivariante_04_validacion.ipynb) · [Resultados de 2026](multivariante_05_test.ipynb) · [Comparación de variables](multivariante_06_comparacion.ipynb) · [Importancia por permutación](multivariante_07_permutation_importance.ipynb)

## El error medio oculta las subidas bruscas

![El 7 de octubre a las 12:00 se observaron 95 µg/m³ y el modelo predijo 36,4. A las 13:00 la concentración bajó a 24 y la predicción subió a 72,4.](docs/pico_foners_2026.png)

El gráfico muestra el máximo observado del periodo de prueba. En este episodio, el modelo acumulativo reaccionó una hora tarde. Para comprobar si esa dificultad se repetía, separé las predicciones según la concentración observada y la de la hora anterior.

| Situación observada en 2026 | Horas | MAE (µg/m³) | Horas altas detectadas |
|---|---:|---:|---:|
| Por debajo del umbral | 7.516 | 3,79 | — |
| Primera hora por encima o en el umbral | 93 | 13,17 | 12 de 93 |
| Segunda hora alta o posterior | 69 | 6,42 | 44 de 69 |

El **97,9 % de las horas** quedó por debajo del umbral. Al inicio de un episodio, el error fue 3,5 veces mayor que en esas horas. La dificultad principal fue anticipar la subida.

El umbral de **49 µg/m³** corresponde al percentil 90 de la muestra de entrenamiento del estudio univariante inicial. Se mantiene fijo para comparar modelos y carece de significado normativo. El F1 combina precisión y sensibilidad para **todas** las horas altas. El recuento de inicios mide específicamente si el pronóstico cruza el umbral cuando la última lectura estaba por debajo.

## ¿Cuánto histórico conviene usar?

Cada enero se vuelve a ajustar un `HistGradientBoostingRegressor` con datos de años anteriores. El **acumulativo** conserva todo el histórico desde 2002. Las **ventanas móviles** utilizan los últimos 1, 3, 5 o 10 años. La estrategia **estacional** ajusta cuatro modelos, uno por estación del año. La **persistencia** repite el último valor de NO₂ observado.

La validación comienza con 2002–2019 como histórico disponible y avanza año a año de 2020 a 2025. Cada año pesa lo mismo en la media. La prueba cubre enero–noviembre de 2026, con datos provisionales.

| Estrategia multivariante | MAE 2020–2025 ↓ | MAE 2026 ↓ | RMSE 2026 ↓ | F1 2026 ↑ |
|---|---:|---:|---:|---:|
| Persistencia | 6,664 | 4,698 | 7,253 | 0,423 |
| Acumulativo | 5,280 | **3,923** | 5,779 | 0,455 |
| Ventana de 1 año | 5,452 | 4,492 | 6,217 | 0,451 |
| Ventana de 3 años | 5,260 | 4,236 | 5,959 | **0,480** |
| Ventana de 5 años | 5,254 | 4,229 | 5,916 | 0,478 |
| Ventana de 10 años | **5,253** | 3,933 | **5,701** | 0,442 |
| Estacional | 5,317 | 3,984 | 5,830 | 0,453 |

El MAE mide el error absoluto medio y el RMSE penaliza más los errores grandes. Ambos se expresan en µg/m³. En validación, las ventanas de 5 y 10 años quedaron prácticamente empatadas. En 2026, solo 0,010 µg/m³ separaron al acumulativo de la ventana de 10 años en MAE. **No hay un ganador claro para todas las métricas.**

## ¿Qué aportan los demás gases?

Para aislar su contribución, entrené ambas variantes con las mismas horas, ventanas y configuración. La univariante usa 18 predictores de NO₂ y calendario. La multivariante añade 32 derivados de NO, O₃, CO y SO₂. **NOx queda excluido** desde la ingesta.

El resultado dependió de la ventana. Añadir los gases redujo el MAE del acumulativo de 3,972 a 3,923 µg/m³ en 2026. Con tres años de histórico, el error subió de 3,946 a 4,236. Para investigar esa diferencia, permuté en conjunto los retardos y estadísticas de cada gas en bloques de 24 observaciones, con 20 repeticiones por grupo y modelo.

El histórico de NO₂ y el calendario fueron los grupos con mayor influencia. En el modelo de tres años, el **20 % de las horas** en que faltaban simultáneamente las lecturas previas de CO y SO₂ concentró el **92 % del exceso de error absoluto** frente al univariante. Los huecos coincidieron sobre todo con el verano, lo que dificulta separar su efecto del estacional.

### Comprobación mediante reentrenamiento

| Predictores del modelo de tres años | MAE 2026 ↓ | F1 2026 ↑ |
|---|---:|---:|
| NO₂ y calendario | 3,946 | 0,494 |
| NO₂, NO, O₃, CO, SO₂ y calendario | 4,236 | 0,480 |
| NO₂, NO, O₃ y calendario | **3,925** | **0,510** |

Al retirar CO y SO₂, el error bajó un 7,34 % respecto al modelo completo. La ventaja sobre el univariante fue de apenas 0,021 µg/m³. Esta hipótesis surgió al examinar 2026, por lo que el resultado es **exploratorio**. El siguiente paso es comprobar si se mantiene en otros cortes temporales y en un periodo nuevo.

## Datos y reproducibilidad

Los 25 archivos anuales de Foners proceden de la [red de vigilancia de la calidad del aire del Govern de les Illes Balears](https://www.caib.es/sites/atmosfera/es/datos_de_las_estaciones_fijas-3184/). La ingesta conserva las lecturas con marca `V`, unifica el cierre de cada intervalo en UTC y convierte el índice a la hora local de Palma. Los huecos se conservan para que un retardo de una hora represente una hora real.

Cada predicción utiliza mediciones hasta la hora anterior y el calendario de la hora objetivo. Se supone que la última medición está disponible al cierre del intervalo. Para comparar con persistencia, se exige que existan tanto el NO₂ observado como el de la hora previa.

### Ejecución local

Desde la raíz del proyecto, en un entorno de Python 3.11, instala las dependencias y abre JupyterLab.

```bash
python -m pip install jupyterlab "numpy<2" pandas==1.5.3 scikit-learn==1.3.0 matplotlib pyarrow openpyxl xlrd threadpoolctl
python -m jupyterlab
```

Comprueba que `data/raw/` contiene únicamente los 25 libros anuales de Foners, en formato XLS para 2002–2023 y XLSX para 2024–2026. Ejecuta los siete notebooks en orden, de arriba abajo.

| Paso | Qué reproduce |
|---|---|
| [01 · Ingesta](multivariante_01_ingesta.ipynb) | Lectura, validación y alineación de las horas |
| [02 · Exploración](multivariante_02_eda.ipynb) | Cobertura, evolución anual y perfiles horarios |
| [03 · Variables](multivariante_03_variables.ipynb) | Retardos, ventanas, calendario y separación de 2026 |
| [04 · Validación](multivariante_04_validacion.ipynb) | Comparación anual de las seis estrategias y la persistencia |
| [05 · Prueba](multivariante_05_test.ipynb) | Errores, horas altas y comienzos de episodio en 2026 |
| [06 · Comparación](multivariante_06_comparacion.ipynb) | Reentrenamiento univariante y multivariante sobre las mismas filas |
| [07 · Interpretación](multivariante_07_permutation_importance.ipynb) | Permutaciones, análisis de ausencias y reentrenamiento sin gases concretos |

[foners_lectura.py](foners_lectura.py) centraliza la lectura de Excel y [foners_modelos.py](foners_modelos.py) comparte el entrenamiento y las métricas. Los resultados se guardan en `data/multivariante/` y `data/comparacion/`.

El notebook 06 reconstruye la referencia univariante sobre el histórico común. Los siete notebooks generan los archivos Parquet necesarios a partir de los 25 libros de Foners.
