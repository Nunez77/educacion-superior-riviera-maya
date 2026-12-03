#!/opt/carreras/.venv/bin/python
"""Solicitudes de nuevo ingreso vs lugares ofertados, norte de QRoo, ANUIES 2020-2021 a 2025-2026.

Solo lee la base. Escribe CSV nuevos en /opt/carreras/salidas/ y se niega a sobrescribir archivos ajenos
(solo reemplaza los que este mismo script generó, listados en SALIDAS).

Definiciones (por programa y ciclo):
  razon_solicitudes_lugares = SNI / LO_REAL                         (LO_REAL > 0)
  no_admitidos              = max(SNI - NI, 0)    pct_no_admitidos = no_admitidos / SNI
  lugares_sin_cubrir        = max(LO_REAL - NI, 0) pct_lugares_sin_cubrir = lugares_sin_cubrir / LO_REAL
  sobredemanda_50           = SNI > 1.5 * LO_REAL
Calidad del registro (columna calidad):
  sin convocatoria        SNI = LO = NI = 0 (no hubo primer ingreso ese ciclo) -> sin indicadores
  solicitudes = lugares   SNI = LO_REAL > 0 y NI < LO_REAL: los lugares parecen copiar las solicitudes;
                          se excluye de rankings y totales agregados
  tres iguales            SNI = LO_REAL = NI > 0 (sin información de selección; 0 no admitidos y 0 vacantes)
  ingreso > lugares / ingreso > solicitudes / solicitudes sin lugares / ingreso sin solicitudes
SNI cuenta solicitudes, no personas: quien solicita en varios programas cuenta varias veces.
"""
import sys
from pathlib import Path

import duckdb

BASE = Path("/opt/carreras")
OUT = BASE / "salidas"
SALIDAS = ["anuies_norte_demanda_programa_ciclo.csv", "anuies_norte_demanda_programa_acumulado.csv",
           "anuies_norte_demanda_institucion_ciclo.csv", "anuies_norte_demanda_campo_ciclo.csv"]
MARCA = BASE / "logs" / "demanda_oferta.generados"  # registro de archivos creados por este script
NORTE = ["Benito Juárez", "Playa del Carmen", "Puerto Morelos", "Tulum", "Cozumel", "Isla Mujeres"]

previos = set(MARCA.read_text().split()) if MARCA.exists() else set()
ajenos = [f for f in SALIDAS if (OUT / f).exists() and f not in previos]
if ajenos:
    sys.exit(f"No se sobrescriben archivos que no generó este script: {ajenos}")

c = duckdb.connect(str(BASE / "carreras.duckdb"), read_only=True)
norm = lambda col: f"regexp_replace(upper(strip_accents(trim({col}))), '\\s+', ' ', 'g')"
INST_EQUIV = {"UNIVERSIDAD ANAHUAC": "UNIVERSIDAD ANAHUAC", "UNIVERSIDAD ANAHUAC - CANCUN": "UNIVERSIDAD ANAHUAC",
              "TECNOLOGICO UNIVERSITARIO PLAYACAR": "GRUPO TECNOLOGICO UNIVERSITARIO"}
inst_n = norm("NOMBRE_INSTITUCION")
inst_g = "CASE " + " ".join(f"WHEN {inst_n} = '{a}' THEN '{b}'" for a, b in INST_EQUIV.items()) + f" ELSE {inst_n} END"
camp_n = norm("NOMBRE_DE_ESCUELA_CAMPUS_FACULTAD")
camp_g = f"""CASE WHEN {camp_n} LIKE '%VIRTUAL%' THEN 'VIRTUAL' WHEN {camp_n} LIKE '%INTERNACIONAL%'
             AND {inst_n} = 'UNIVERSIDAD DEL SUR' THEN 'INTERNACIONAL' ELSE 'SEDE' END"""
mod_g = f"CASE WHEN {norm('MODALIDAD')} IN ('MIXTA','NO ESCOLARIZADA') THEN 'NO ESCOLARIZADA/MIXTA' ELSE {norm('MODALIDAD')} END"
muns = ", ".join(f"'{m}'" for m in NORTE)

c.execute(f"""CREATE TEMP TABLE raw AS
    SELECT *, CASE WHEN MUNICIPIO_CORREGIDO = 'Playa del Carmen' THEN 'Solidaridad' ELSE MUNICIPIO_CORREGIDO END municipio,
           md5(concat_ws('|', MUNICIPIO_CORREGIDO, {inst_g}, {camp_g})) ki,
           md5(concat_ws('|', MUNICIPIO_CORREGIDO, {inst_g}, {camp_g}, {norm('NIVEL')}, {mod_g}, {norm('CARRERA')})) k
    FROM anuies_programas WHERE ENTIDAD = 'QUINTANA ROO' AND MUNICIPIO_CORREGIDO IN ({muns})""")
c.execute("""CREATE TEMP TABLE nombres AS SELECT ki, arg_max(NOMBRE_INSTITUCION, CICLO) institucion,
             arg_max(NOMBRE_DE_ESCUELA_CAMPUS_FACULTAD, CICLO) campus FROM raw GROUP BY ki""")
# Un registro por programa y ciclo (se suman las modalidades NO ESCOLARIZADA y MIXTA si coexisten)
c.execute("""CREATE TEMP TABLE pc AS
    SELECT CICLO ciclo, k, any_value(municipio) municipio, any_value(SOSTENIMIENTO) sostenimiento,
           any_value(n.institucion) institucion, any_value(n.campus) campus, any_value(NIVEL) nivel,
           string_agg(DISTINCT MODALIDAD, ' + ' ORDER BY MODALIDAD) modalidad,
           any_value(CAMPO_AMPLIO) campo_amplio, any_value(CAMPO_ESPECIFICO) campo_especifico,
           arg_max(CARRERA, CICLO) programa,
           coalesce(sum(SNI),0) solicitudes, coalesce(sum(LO_REAL),0) lugares, coalesce(sum(NI),0) nuevo_ingreso
    FROM raw JOIN nombres n USING (ki) GROUP BY CICLO, k""")
c.execute("""CREATE TEMP TABLE pci AS SELECT *,
    CASE WHEN solicitudes = 0 AND lugares = 0 AND nuevo_ingreso = 0 THEN 'sin convocatoria'
         WHEN solicitudes > 0 AND solicitudes = lugares AND nuevo_ingreso < lugares THEN 'solicitudes = lugares'
         WHEN solicitudes > 0 AND solicitudes = lugares AND lugares = nuevo_ingreso THEN 'tres iguales'
         WHEN nuevo_ingreso > 0 AND solicitudes = 0 THEN 'ingreso sin solicitudes'
         WHEN solicitudes > 0 AND lugares = 0 THEN 'solicitudes sin lugares'
         WHEN nuevo_ingreso > solicitudes THEN 'ingreso > solicitudes'
         WHEN nuevo_ingreso > lugares THEN 'ingreso > lugares'
         ELSE 'ok' END calidad,
    greatest(solicitudes - nuevo_ingreso, 0) no_admitidos,
    greatest(lugares - nuevo_ingreso, 0) lugares_sin_cubrir
    FROM pc""")
c.execute("""CREATE TEMP TABLE ind AS SELECT *,
    CASE WHEN lugares > 0 THEN round(solicitudes / lugares, 3) END razon_solicitudes_lugares,
    CASE WHEN solicitudes > 0 THEN round(no_admitidos / solicitudes, 4) END pct_no_admitidos,
    CASE WHEN lugares > 0 THEN round(lugares_sin_cubrir / lugares, 4) END pct_lugares_sin_cubrir,
    (lugares > 0 AND solicitudes > 1.5 * lugares) sobredemanda_50,
    (lugares_sin_cubrir > 0) con_lugares_sin_cubrir,
    calidad NOT IN ('sin convocatoria', 'solicitudes = lugares') usable
    FROM pci""")


def copy(sql, name):
    c.execute(f"COPY ({sql}) TO '{OUT / name}' (HEADER, DELIMITER ',')")
    n = c.execute(f"SELECT count(*) FROM read_csv('{OUT / name}', header=true)").fetchone()[0]
    print(f"{name}: {n} filas")


copy("""SELECT ciclo, municipio, sostenimiento, institucion, campus, nivel, modalidad, campo_amplio, campo_especifico,
        programa, solicitudes, lugares, nuevo_ingreso, razon_solicitudes_lugares, no_admitidos, pct_no_admitidos,
        lugares_sin_cubrir, pct_lugares_sin_cubrir, sobredemanda_50, con_lugares_sin_cubrir, calidad, k AS id_programa
     FROM ind ORDER BY municipio, institucion, campus, nivel, programa, ciclo""", SALIDAS[0])

# Acumulado 6 ciclos por programa, solo ciclos usables; se informan los ciclos excluidos
c.execute("""CREATE TEMP TABLE acum AS SELECT k id_programa, any_value(municipio) municipio,
        any_value(sostenimiento) sostenimiento, arg_max(institucion, ciclo) institucion, arg_max(campus, ciclo) campus,
        any_value(nivel) nivel, arg_max(modalidad, ciclo) modalidad, any_value(campo_amplio) campo_amplio,
        arg_max(programa, ciclo) programa,
        count(*) FILTER (WHERE usable) ciclos_usables,
        count(*) FILTER (WHERE calidad = 'solicitudes = lugares') ciclos_solicitudes_eq_lugares,
        string_agg(DISTINCT ciclo, ' ' ORDER BY ciclo) FILTER (WHERE usable) ciclos,
        sum(solicitudes) FILTER (WHERE usable) solicitudes, sum(lugares) FILTER (WHERE usable) lugares,
        sum(nuevo_ingreso) FILTER (WHERE usable) nuevo_ingreso,
        sum(no_admitidos) FILTER (WHERE usable) no_admitidos,
        sum(lugares_sin_cubrir) FILTER (WHERE usable) lugares_sin_cubrir,
        count(*) FILTER (WHERE usable AND sobredemanda_50) ciclos_sobredemanda_50,
        count(*) FILTER (WHERE usable AND con_lugares_sin_cubrir) ciclos_con_lugares_sin_cubrir,
        max(no_admitidos) FILTER (WHERE usable AND ciclo = '2025-2026') no_admitidos_2025_26,
        max(lugares_sin_cubrir) FILTER (WHERE usable AND ciclo = '2025-2026') lugares_sin_cubrir_2025_26,
        max(razon_solicitudes_lugares) FILTER (WHERE usable AND ciclo = '2025-2026') razon_2025_26
    FROM ind GROUP BY k""")
copy("""SELECT *, CASE WHEN lugares > 0 THEN round(solicitudes / lugares, 3) END razon_solicitudes_lugares,
        CASE WHEN solicitudes > 0 THEN round(no_admitidos / solicitudes, 4) END pct_no_admitidos,
        CASE WHEN lugares > 0 THEN round(lugares_sin_cubrir / lugares, 4) END pct_lugares_sin_cubrir,
        (lugares > 0 AND solicitudes > 1.5 * lugares) sobredemanda_50_acumulada,
        rank() OVER (ORDER BY no_admitidos DESC NULLS LAST) rank_demanda_insatisfecha,
        rank() OVER (ORDER BY lugares_sin_cubrir DESC NULLS LAST) rank_lugares_sin_cubrir
     FROM acum ORDER BY rank_demanda_insatisfecha""", SALIDAS[1])

agg = """count(*) FILTER (WHERE usable) programas_usables,
        count(*) FILTER (WHERE calidad = 'solicitudes = lugares') programas_excluidos_solicitudes_eq_lugares,
        sum(solicitudes) FILTER (WHERE usable) solicitudes, sum(lugares) FILTER (WHERE usable) lugares,
        sum(nuevo_ingreso) FILTER (WHERE usable) nuevo_ingreso,
        round(sum(solicitudes) FILTER (WHERE usable) / nullif(sum(lugares) FILTER (WHERE usable), 0), 3) razon_solicitudes_lugares,
        sum(no_admitidos) FILTER (WHERE usable) no_admitidos,
        round(sum(no_admitidos) FILTER (WHERE usable) / nullif(sum(solicitudes) FILTER (WHERE usable), 0), 4) pct_no_admitidos,
        sum(lugares_sin_cubrir) FILTER (WHERE usable) lugares_sin_cubrir,
        round(sum(lugares_sin_cubrir) FILTER (WHERE usable) / nullif(sum(lugares) FILTER (WHERE usable), 0), 4) pct_lugares_sin_cubrir,
        count(*) FILTER (WHERE usable AND sobredemanda_50) programas_sobredemanda_50,
        count(*) FILTER (WHERE usable AND con_lugares_sin_cubrir) programas_con_lugares_sin_cubrir"""
copy(f"""SELECT ciclo, municipio, sostenimiento, institucion, campus, {agg} FROM ind
     GROUP BY ALL ORDER BY institucion, campus, ciclo""", SALIDAS[2])
copy(f"""SELECT ciclo, coalesce(campo_amplio, 'Total norte QRoo') campo_amplio, campo_especifico,
        CASE WHEN campo_especifico IS NOT NULL THEN 'específico' WHEN campo_amplio IS NOT NULL THEN 'amplio' ELSE 'total' END nivel_agregacion,
        {agg} FROM ind GROUP BY GROUPING SETS ((ciclo, campo_amplio, campo_especifico), (ciclo, campo_amplio), (ciclo))
     ORDER BY ciclo, campo_amplio NULLS FIRST, campo_especifico NULLS FIRST""", SALIDAS[3])

MARCA.write_text("\n".join(SALIDAS) + "\n")
c.close()
