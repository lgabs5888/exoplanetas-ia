# Detección de exoplanetas con IA

Sistema inteligente que predice si una estrella tiene un exoplaneta a partir de su **curva de luz** (brillo en el tiempo), usando datos reales del telescopio espacial Kepler de la NASA.

Proyecto final de la materia **Taller de Sistemas Inteligentes** — 8vo semestre de Ingeniería de Sistemas.

El proyecto se divide en tres repositorios:

| Repositorio | Contenido |
|---|---|
| **exoplanetas-ia** (este) | Investigación del modelo: notebooks de las fases 1 a 4 de CRISP-ML(Q), módulo de preprocesamiento y script que divide el dataset en los archivos de carga |
| [exoplanetas-api](https://github.com/lgabs5888/exoplanetas-api) | Servicio de IA: API REST y base de datos; entrena el modelo con los datos cargados desde la interfaz (fases 5 y 6) |
| [exoplanetas-web](https://github.com/lgabs5888/exoplanetas-web) | Aplicación web que consume todos los endpoints del servicio |

## Problema

Cuando un planeta pasa delante de su estrella, el brillo baja un poco y de forma periódica (método de tránsito). El modelo aprende a reconocer ese patrón.

- **Tipo de tarea:** aprendizaje supervisado, clasificación binaria (1 = tiene planeta, 0 = no tiene).
- **Dataset:** [Kepler Labelled Time Series Data](https://www.kaggle.com/datasets/keplersmachines/kepler-labelled-time-series-data). Tiene 5.087 estrellas de entrenamiento (37 con planeta) y 570 de prueba (5 con planeta), con 3.197 mediciones de brillo cada una.
- **Criterios de éxito:** recall ≥ 0,8 y F1 ≥ 0,6 en la clase "con planeta".
- **Metodología:** CRISP-ML(Q).

## Estructura del repositorio

```
exoplanetas-ia/
├── data/          Datos (no se suben a Git; ver data/README.md)
├── notebooks/     Análisis exploratorio, preparación y entrenamiento
├── src/           Código reutilizable (preprocesamiento, modelo)
├── scripts/       dividir_datos.py: genera los archivos de carga para el sistema
├── tests/         Pruebas automáticas
├── models/        Modelo de referencia del notebook 03 (modelo_v1.ubj + métricas en modelo_v1.json)
└── docs/          Cronograma, resultados y documentación
```

## Avance (CRISP-ML(Q))

| Fase | Fechas | Estado |
|---|---|---|
| 1. Comprensión del negocio y de los datos | 10 nov | Completa |
| 2. Preparación de datos | 11 – 13 nov | Completa |
| 3. Ingeniería del modelo | 14 – 17 nov | Completa: XGBoost con profundidad 2, AP 0,74 en validación cruzada |
| 4. Evaluación del modelo | 18 nov | Completa: recall 0,80, precisión 0,67 y F1 0,73 en exoTest |
| 5. Despliegue: backend y API REST (19), frontend (20) | 19 – 20 nov | En [exoplanetas-api](https://github.com/lgabs5888/exoplanetas-api) y [exoplanetas-web](https://github.com/lgabs5888/exoplanetas-web) |
| 6. Monitoreo y mantenimiento | 21 nov | En exoplanetas-api: validación humana de predicciones, métricas por versión, reentrenamiento y cambio de versión activa |
| Cierre: documentación, ensayo y presentación | 22 – 23 nov | Presentación el 23 nov |

Las fases son secuenciales y no comparten días. El detalle está en [docs/cronograma.md](docs/cronograma.md).

## Notebooks

| Notebook | Fases | Contenido |
|---|---|---|
| `01_exploracion_y_preparacion.ipynb` | 1 y 2 | Ficha del problema, análisis exploratorio y pipeline de limpieza |
| `02_modelado.ipynb` | 2 (cierre) y 3 | Validación de parámetros y comparación de 4 modelos con validación cruzada |
| `03_ajuste_y_evaluacion.ipynb` | 3 (cierre) y 4 | Ajuste de XGBoost, elección del umbral, evaluación en exoTest y exportación del modelo |

## Modelo final

| | Validación cruzada | Prueba (exoTest) |
|---|---|---|
| Recall | 0,68 | 0,80 (4 de 5 planetas) |
| Precisión | 0,78 | 0,67 |
| F1 | 0,72 | 0,73 |
| AP | 0,74 | 0,67 |

XGBoost (400 árboles, profundidad 2) sobre el espectro de Fourier de la curva limpia, con umbral de decisión 0,10. El notebook guarda el modelo en `models/modelo_v1.ubj` como referencia de la investigación, pero la API ya no lo usa (ver la sección siguiente).

## Archivos de carga para el sistema

El sistema ([exoplanetas-api](https://github.com/lgabs5888/exoplanetas-api) y [exoplanetas-web](https://github.com/lgabs5888/exoplanetas-web)) empieza con la base de datos vacía y se alimenta cargando archivos CSV desde la interfaz. Para preparar esos archivos escribí `scripts/dividir_datos.py`:

```bash
python scripts/dividir_datos.py --train data/exoTrain.csv --test data/exoTest.csv --salida datos_carga
```

El script une `exoTrain.csv` y `exoTest.csv` (5657 estrellas, 42 con planeta) y los reparte de forma estratificada por `LABEL` (semilla 42), para que cada archivo conserve la proporción de estrellas con planeta:

| Archivo | Parte | Filas | Uso |
|---|---|---|---|
| `carga_1_inicial_60.csv` | 60 % | 3394 (25 con planeta) | Carga inicial y primer entrenamiento (versión `v1`) |
| `carga_2_nuevos_30.csv` | 30 % | 1777 = 1697 nuevas (13 con planeta) + 30 duplicadas + 50 inválidas | Segunda carga y reentrenamiento (versión `v2`) |
| `predecir_10.csv` | 10 % | 566 (4 con planeta), sin la columna `LABEL` | Estrellas nuevas para predecir |
| `respuestas_predecir_10.csv` | | 566 | Valor real de cada fila de `predecir_10.csv`, para validarlas a mano |
| `predecir_lote_20.csv` | | 20 (4 con planeta) | Lote corto de `predecir_10.csv` para una demostración rápida |
| `respuestas_lote_20.csv` | | 20 | Valor real del lote de 20 |

En la segunda carga agregué a propósito 30 filas que ya están en la carga inicial y 50 filas dañadas (flujo vacío, texto en lugar de número, valor infinito, `LABEL` vacío o fuera de 1 y 2), para probar que la API valida fila por fila. Al cargarla, el sistema informa: "Se enviaron 1777 filas para carga: se cargaron exitosamente 1697 filas; 30 filas no fueron cargadas por duplicidad; 50 filas eran inválidas."

La carpeta `datos_carga/` está en `.gitignore`: los archivos pesan cerca de 300 MB y se generan con el script.

### Relación con la API

La API ya no usa el modelo exportado por el notebook. El modelo se entrena desde la interfaz con los datos guardados en la base de datos (las filas cargadas más las predicciones que una persona validó), y en cada entrenamiento uso los hiperparámetros que elegí en el notebook 03: `n_estimators=400`, `max_depth=2`, `learning_rate=0.05`, `subsample=0.8`, `colsample_bytree=0.3`, `min_child_weight=1` y `reg_lambda=1.0`, con el mismo preprocesamiento (limpieza de la curva y espectro de Fourier). El umbral de decisión se recalcula en cada versión con validación cruzada.

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
pytest                     # pruebas del preprocesamiento
```

Los notebooks se pueden abrir directamente en Google Colab: descargan el dataset de Kaggle con `kagglehub`.

## Control de versiones

- `main`: versiones estables, una por fase terminada (con etiqueta, por ejemplo `fase-1`).
- `develop`: integración del trabajo en curso.
- `feature/<nombre>`: una rama por tarea, que se une a `develop` al terminarla.
- Los commits siguen el formato *Conventional Commits*: `feat:`, `fix:`, `docs:`, `test:`, `chore:`.
