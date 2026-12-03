#!/opt/carreras/.venv/bin/python
"""ENOE 2024T4-2026T3: medianas de ingreso de licenciatura o más en pesos del tercer trimestre de 2026.

Encargo del Pulse, 3-dic-2026 (educacion-superior-riviera-maya, corrección). Mismo universo y filtros que
enoe_comparativo.py y enoe_enfermeria.py: r_def = 0, c_res 1 o 3, 15 a 98 años, cs_p13_1 7-9; ocupados (clase2 = 1)
con ing7c 1-5 e ingocup > 0; variante 30h con hrsocup >= 30; mediana ponderada con fac_tri (valor inferior en
empates, la misma wmedian).

DEFLACTOR: INPC general nacional del INEGI (base 2a quincena de julio de 2018 = 100), datos abiertos
conjunto_de_datos_inpc_indicador_mensual_csv.zip, bajado el 3-dic-2026 a raw/inpc/ y verificado por sha256 antes de
leerse. Concepto filtrado por el que termina en «Precios al Consumidor (INPC)» (el archivo trae siete series con la
misma fecha). El índice de cada trimestre de la ENOE es el promedio de sus tres meses; cada ingocup se multiplica por
INPC(2026T3) / INPC(trimestre) y la mediana se calcula sobre el ingreso ya deflactado.

Grupos: cada campo amplio (cs_p14_c[:2], 99 = no especificado), el total y Enfermería (cs_p14_c 092*), en Cancún
(cd_a = 41) y en el total nacional. Escribe también la mediana nominal, que tiene que reproducir las salidas de
enoe_comparativo.py y enoe_enfermeria.py (el cotejo lo hace genera_tablas.py de la pieza).
Solo lee la base; no escribe en la bitácora. No sobrescribe archivos que no haya generado.
"""
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

BASE = Path("/opt/carreras")
OUT = BASE / "salidas"
MARCA = BASE / "logs" / "enoe_ingreso_real.generados"
ZIP = BASE / "raw" / "inpc" / "conjunto_de_datos_inpc_indicador_mensual_csv.zip"
ZIP_SHA = "373a1962c4039d64fc3e889774e959c00a027c51022a2f696ea4706703535760"
SALIDAS = ["enoe_ingreso_real_2026t3.csv", "inpc_trimestral_enoe_2024t4_2026t3.csv"]
CAMPO = {"01": "Educación", "02": "Artes y humanidades", "03": "Ciencias sociales y derecho",
         "04": "Administración y negocios", "05": "Ciencias naturales, matemáticas y estadística",
         "06": "Tecnologías de la información y la comunicación", "07": "Ingeniería, manufactura y construcción",
         "08": "Agronomía y veterinaria", "09": "Ciencias de la salud", "10": "Servicios", "99": "No especificado"}

previos = set(MARCA.read_text().split()) if MARCA.exists() else set()
ajenos = [f for f in SALIDAS if (OUT / f).exists() and f not in previos]
if ajenos:
    sys.exit(f"No se sobrescriben archivos que no generó este script: {ajenos}")
raw = ZIP.read_bytes()
if hashlib.sha256(raw).hexdigest() != ZIP_SHA:
    sys.exit("ABORTA sha256 del zip del INPC")
z = zipfile.ZipFile(io.BytesIO(raw))
inpc = pd.read_csv(io.BytesIO(z.read("conjunto_de_datos/conjunto_de_datos_inpc_mensual.csv")), dtype=str)
inpc = inpc[inpc["CONCEPTO"].str.endswith("Precios al Consumidor (INPC)")]
inpc["anio"] = inpc["FECHA"].str[6:10].astype(int)
inpc["mes"] = inpc["FECHA"].str[3:5].astype(int)
inpc["VALOR"] = inpc["VALOR"].astype(float)
M = {(a, m): v for a, m, v in zip(inpc["anio"], inpc["mes"], inpc["VALOR"])}
TRIM = {}
for a, t in ((2024, 4), (2025, 1), (2025, 2), (2025, 3), (2025, 4), (2026, 1), (2026, 2), (2026, 3)):
    meses = [(a, 3 * t - 2), (a, 3 * t - 1), (a, 3 * t)]
    if not all(k in M for k in meses):
        sys.exit(f"ABORTA falta INPC de {a}T{t}")
    TRIM[f"{a}T{t}"] = sum(M[k] for k in meses) / 3
REF = TRIM["2026T3"]
FACTOR = {p: REF / v for p, v in TRIM.items()}


def wmedian(x, w):
    o = np.argsort(x, kind="stable")
    x, w = np.asarray(x)[o], np.asarray(w)[o]
    cw = np.cumsum(w)
    return float(x[np.searchsorted(cw, cw[-1] / 2)])


c = duckdb.connect(str(BASE / "carreras.duckdb"), read_only=True)
d = c.execute("""SELECT periodo, cd_a = '41' AS cancun, cs_p14_c, clase2, ing7c, ingocup, hrsocup, fac_tri
    FROM enoe_hist_sdem
    WHERE try_cast(r_def AS INT) = 0 AND c_res IN (1, 3) AND eda BETWEEN 15 AND 98 AND cs_p13_1 IN (7, 8, 9)""").df()
c.close()
assert set(d["periodo"]) == set(TRIM), sorted(set(d["periodo"]))
d["campo_cod"] = d["cs_p14_c"].str[:2].fillna("99")
d["campo_cod"] = d["campo_cod"].where(d["campo_cod"].isin(CAMPO), "99")
d["enf"] = d["cs_p14_c"].fillna("").str[:3].eq("092")
d["ing_real"] = d["ingocup"] * d["periodo"].map(FACTOR)

filas = []
for universo, h30 in (("licenciatura o más", False), ("ocupados 30 h o más, ingreso positivo", True)):
    for ambito, g0 in (("Cancún", d[d["cancun"]]), ("Nacional", d)):
        ocu = g0["clase2"].eq(1)
        if h30:
            ocu = ocu & g0["hrsocup"].ge(30)
        gi = g0[ocu & g0["ing7c"].between(1, 5) & g0["ingocup"].gt(0)]
        grupos = [("TOTAL", "Todos los campos", gi)] + [(k, v, gi[gi["campo_cod"] == k]) for k, v in CAMPO.items()]
        grupos.append(("092", "Enfermería", gi[gi["enf"]]))
        for cod, nom, g in grupos:
            filas.append({"universo": universo, "ambito": ambito, "grupo_cod": cod, "grupo": nom,
                          "casos_con_ingreso": len(g),
                          "mediana_nominal": round(wmedian(g["ingocup"], g["fac_tri"])) if len(g) else np.nan,
                          "mediana_pesos_2026t3": round(wmedian(g["ing_real"], g["fac_tri"])) if len(g) else np.nan})
r = pd.DataFrame(filas)
r.to_csv(OUT / SALIDAS[0], index=False, encoding="utf-8")
pd.DataFrame([{"periodo": p, "inpc_promedio_trimestre": round(v, 6), "factor_a_2026t3": round(FACTOR[p], 6)}
              for p, v in TRIM.items()]).to_csv(OUT / SALIDAS[1], index=False, encoding="utf-8")
MARCA.write_text("\n".join(SALIDAS) + "\n")
print(pd.DataFrame([{"periodo": p, "inpc": round(v, 4), "factor": round(FACTOR[p], 4)} for p, v in TRIM.items()]).to_string(index=False))
print(r.to_string(index=False))
