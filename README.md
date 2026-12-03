# Educación superior y empleo en la Riviera Maya

Datos y código de las tablas de la pieza del Riviera Maya Economic Pulse sobre
educación superior en la Riviera Maya (Playa del Carmen, Puerto Morelos y Tulum),
con Cancún como comparación.

## Qué hay aquí

```
genera_tablas.py   Genera las nueve tablas y las cifras de prosa desde insumos/,
                   verificando el sello de cada insumo antes de leerlo
insumos/           Derivados de la base del Pulse (ANUIES, ENOE, OIT, DENUE),
                   copiados el 3 de diciembre de 2026 y sellados (SHA256SUMS.txt);
                   demanda_oferta.py documenta los filtros de calidad de ANUIES
data/              Las tablas de la pieza en CSV (t1 a t9) y cifras_prosa.csv
```

| Archivo | Contenido |
|---|---|
| `t1_matricula_riviera.csv` | Matrícula por municipio de la Riviera Maya, 2020-2021 y 2025-2026 |
| `t2_matricula_comparacion.csv` | Lo mismo para Benito Juárez, Cozumel e Isla Mujeres |
| `t3_solicitudes_riviera_ciclo.csv` | Lugares, solicitudes, primer ingreso, no admitidas y lugares sin cubrir, Riviera Maya, por ciclo |
| `t4_solicitudes_riviera_campo.csv` | Lo mismo por campo amplio de formación, suma de seis ciclos |
| `t5_solicitudes_cancun_campo.csv` | Lo mismo para Benito Juárez |
| `t6_enoe_profesionistas_cancun.csv` | Personas con licenciatura o más: ocupación, informalidad e ingreso, Cancún y nacional |
| `t7_ia_ocupaciones_cancun.csv` | Ocupaciones de Cancún con más empleo en los gradientes 3 y 4 de exposición (OIT) |
| `t8_establecimientos_riviera.csv` | Establecimientos activos por municipio, noviembre de 2022, 2024 y 2026 |
| `t9_establecimientos_comparacion.csv` | Lo mismo para los municipios de comparación |

## Reproducir

```sh
cd insumos && shasum -a 256 -c SHA256SUMS.txt && cd ..
python3 -I genera_tablas.py     # escribe t*.tsv y cifras_prosa.tsv junto al script
```

Los TSV que escribe el script son, celda por celda, los CSV de `data/`.

## Notas de método

- **Solicitudes no son personas.** Quien solicita en varios programas cuenta una vez en cada uno.
- **La ANUIES no registra admitidos.** «Solicitudes que no terminaron en inscripción» son solicitudes de nuevo ingreso
  menos nuevo ingreso (`SNI - NI`), por programa y ciclo: incluyen a quien fue aceptado y no se inscribió. «Lugares de
  nuevo ingreso sin cubrir» son lugares ofertados menos nuevo ingreso (`LO_REAL - NI`). Las dos valen cero si el nuevo
  ingreso es mayor.
- Se excluyen los registros sin convocatoria y los que reportan las mismas solicitudes que lugares con un
  primer ingreso menor (570 registros), como en `insumos/demanda_oferta.py`.
- Tulum no registra programas en el anuario en 2020-2021.
- La ENOE no da resultados de Playa del Carmen: las cifras de empleo son de Cancún (ciudad autorrepresentada 41).
- **Ingresos en pesos del tercer trimestre de 2026** (corrección del 3-dic-2026). Cada ingreso de la ENOE se ajusta
  por la variación del INPC general del INEGI entre el promedio de su trimestre y el del tercer trimestre de 2026, y la
  mediana se calcula sobre el ingreso ya deflactado, en Cancún y en el total nacional por igual
  (`insumos/enoe_ingreso_real.py`, con el INPC en `insumos/conjunto_de_datos_inpc_indicador_mensual_csv.zip`).
  `genera_tablas.py` comprueba que la mediana nominal de ese script reproduce la publicada antes de usar la real.
- La mediana de Cancún no se publica con menos de 30 casos con ingreso (`n < 30`). La fila «No especificado» (11
  casos) no va en `t6`; esos casos sí cuentan en «Todos los campos».
- DENUE: las variaciones son diferencias entre cortes, no aperturas ni cierres.

## Licencias

Código: MIT (`LICENSE`). Datos: CC BY 4.0 (`LICENSE-DATA`).
