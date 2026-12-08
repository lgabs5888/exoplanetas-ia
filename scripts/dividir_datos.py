"""Divide el dataset de Kepler en los archivos que se cargan desde la interfaz de usuario.

Une exoTrain.csv y exoTest.csv (5657 estrellas, 42 con planeta) y los reparte de forma
estratificada, para que cada archivo tenga la misma proporción de estrellas con planeta:

  carga_1_inicial_60.csv    60 %  primer entrenamiento (la base de datos empieza vacía)
  carga_2_nuevos_30.csv     30 %  segunda carga, con 30 filas duplicadas de la carga 1
                                  y 50 filas inválidas agregadas a propósito, para probar
                                  la validación fila por fila
  predecir_10.csv           10 %  estrellas nuevas para predecir (sin la columna LABEL)
  respuestas_predecir_10.csv      valor real de cada fila de predecir_10.csv, para
                                  validarlas a mano en la pantalla "Validar"
  predecir_lote_20.csv            20 filas de predecir_10.csv (incluye sus 4 planetas)
                                  para una demostración rápida
  respuestas_lote_20.csv          valor real de predecir_lote_20.csv

Uso:
  python dividir_datos.py --train data/exoTrain.csv --test data/exoTest.csv --salida datos_carga
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

SEMILLA = 42
DUPLICADAS = 30
INVALIDAS = 50


def filas_invalidas(base: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Copia filas reales y las daña de 5 formas distintas (10 filas de cada tipo)."""
    malas = base.sample(INVALIDAS, random_state=SEMILLA).astype(object).reset_index(drop=True)
    flux = [c for c in malas.columns if c.startswith("FLUX.")]
    for i in range(INVALIDAS):
        col = flux[rng.integers(len(flux))]
        tipo = i % 5
        if tipo == 0:
            malas.at[i, col] = ""            # valor de flujo vacío
        elif tipo == 1:
            malas.at[i, col] = "abc"         # texto en lugar de número
        elif tipo == 2:
            malas.at[i, "LABEL"] = 3         # etiqueta fuera de 1 y 2
        elif tipo == 3:
            malas.at[i, "LABEL"] = ""        # etiqueta vacía
        else:
            malas.at[i, col] = "inf"         # valor infinito
    return malas


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--train", default="data/exoTrain.csv")
    p.add_argument("--test", default="data/exoTest.csv")
    p.add_argument("--salida", default="datos_carga")
    a = p.parse_args()

    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEMILLA)

    todo = pd.concat([pd.read_csv(a.train), pd.read_csv(a.test)], ignore_index=True)

    # 60 % / 40 %, y el 40 % en 30 % / 10 %, siempre estratificado por LABEL
    c1, resto = train_test_split(todo, train_size=0.60, stratify=todo["LABEL"], random_state=SEMILLA)
    c2, c3 = train_test_split(resto, train_size=0.75, stratify=resto["LABEL"], random_state=SEMILLA)

    c1.to_csv(salida / "carga_1_inicial_60.csv", index=False)

    duplicadas = c1.sample(DUPLICADAS, random_state=SEMILLA)
    invalidas = filas_invalidas(c1, rng)
    c2_mezcla = pd.concat([c2.astype(object), duplicadas.astype(object), invalidas], ignore_index=True)
    c2_mezcla = c2_mezcla.sample(frac=1, random_state=SEMILLA).reset_index(drop=True)
    c2_mezcla.to_csv(salida / "carga_2_nuevos_30.csv", index=False)

    c3 = c3.reset_index(drop=True)
    c3.drop(columns="LABEL").to_csv(salida / "predecir_10.csv", index=False)
    pd.DataFrame({"fila": np.arange(1, len(c3) + 1), "LABEL": c3["LABEL"],
                  "resultado_real": np.where(c3["LABEL"] == 2, "Con planeta", "Sin planeta")}
                 ).to_csv(salida / "respuestas_predecir_10.csv", index=False)

    planetas = c3.index[c3["LABEL"] == 2].tolist()
    otras = c3.index[c3["LABEL"] == 1].tolist()[: 20 - len(planetas)]
    lote = c3.loc[sorted(planetas + otras)].reset_index(drop=True)
    lote.drop(columns="LABEL").to_csv(salida / "predecir_lote_20.csv", index=False)
    pd.DataFrame({"fila": np.arange(1, len(lote) + 1), "LABEL": lote["LABEL"],
                  "resultado_real": np.where(lote["LABEL"] == 2, "Con planeta", "Sin planeta")}
                 ).to_csv(salida / "respuestas_lote_20.csv", index=False)

    print("Total:", len(todo), "estrellas,", int((todo.LABEL == 2).sum()), "con planeta")
    print(f"carga_1_inicial_60.csv : {len(c1)} filas ({int((c1.LABEL == 2).sum())} con planeta)")
    print(f"carga_2_nuevos_30.csv  : {len(c2_mezcla)} filas = {len(c2)} nuevas "
          f"({int((c2.LABEL == 2).sum())} con planeta) + {DUPLICADAS} duplicadas + {INVALIDAS} inválidas")
    print(f"predecir_10.csv        : {len(c3)} filas ({int((c3.LABEL == 2).sum())} con planeta)")
    print(f"predecir_lote_20.csv   : {len(lote)} filas ({int((lote.LABEL == 2).sum())} con planeta)")


if __name__ == "__main__":
    main()
