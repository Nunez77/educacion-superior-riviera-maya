"""Tablas y cifras de prosa de `educacion-superior-riviera-maya`, 3-dic-2026. Ninguna cifra se teclea.

INSUMOS: insumos/*.csv, copias de /opt/carreras/salidas/ del VPS bajadas el 3-dic-2026 y selladas en
insumos/SHA256SUMS.txt (hashes iguales a los del VPS, ver vps_sha256_20261203.txt). Cada insumo se verifica contra
el sello antes de leerse; si no cuadra, aborta.
Corrección del 3-dic-2026: más enoe_ingreso_real_2026t3.csv, inpc_trimestral_enoe_2024t4_2026t3.csv y su script
enoe_ingreso_real.py (VPS), y el zip del INPC del INEGI que ese script lee (hashes en vps_sha256_20261203_correccion.txt).

DECISIONES
  1. Riviera Maya = Playa del Carmen (Solidaridad en la fuente), Puerto Morelos y Tulum. Cancún = Benito Juárez en
     ANUIES y DENUE; en la ENOE, la ciudad autorrepresentada 41 (Benito Juárez y la parte continental de Isla Mujeres).
  2. Solicitudes, lugares y primer ingreso: los filtros de calidad de demanda_oferta.py (VPS). Se excluyen los
     registros «sin convocatoria» y «solicitudes = lugares»; se suman los seis ciclos.
  3. Tulum no registra programas en el anuario en 2020-2021: su matrícula de ese ciclo cuenta como 0 y su variación
     no se calcula.
  4. Porcentajes a un decimal con el redondeo de Python sobre el cociente exacto.
Uso: python3 -I genera_tablas.py   (escribe t*.tsv y cifras_prosa.tsv)
"""
import csv, hashlib, os, sys
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
INS = os.path.join(AQUI, 'insumos')
SELLO = {}
for l in open(os.path.join(INS, 'SHA256SUMS.txt'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        h, n = l.rstrip('\n').split(None, 1)
        SELLO[n.strip().removeprefix('./')] = h


def lee(nombre):
    ruta = os.path.join(INS, nombre)
    if SELLO.get(nombre) != hashlib.sha256(open(ruta, 'rb').read()).hexdigest():
        sys.exit(f'ABORTA sello: {nombre}')
    return list(csv.DictReader(open(ruta, encoding='utf-8')))


def escribe(nombre, filas):
    with open(os.path.join(AQUI, nombre), 'w', encoding='utf-8', newline='') as f:
        csv.writer(f, delimiter='\t', lineterminator='\n').writerows(filas)


f0 = lambda x: f'{x:,.0f}'
pct = lambda a, b: f'{a / b * 100:.1f} %'
var = lambda a, b: f'{(b - a) / a * 100:.1f} %'
CIFRAS = []   # (clave, valor tal como va en la prosa)
cifra = lambda k, v: CIFRAS.append((k, v)) or v

RIVIERA = ['Solidaridad', 'Puerto Morelos', 'Tulum']
NOMBRE = {'Solidaridad': 'Playa del Carmen', 'Benito Juárez': 'Benito Juárez', 'Puerto Morelos': 'Puerto Morelos',
          'Tulum': 'Tulum', 'Cozumel': 'Cozumel', 'Isla Mujeres': 'Isla Mujeres'}

# ---------- matrícula (ANUIES) ----------
mat = {(r['municipio'], r['nivel']): r for r in lee('anuies_norte_qroo_resumen_municipio_nivel.csv')}
m = lambda mun, niv, c: int(mat[(mun, niv)][c] or 0) if (mun, niv) in mat else 0
COLS = ['Municipio', 'Matrícula 2020-2021', 'Matrícula 2025-2026', 'Variación', 'Variación %']


def fila_mat(mun):
    a, b = m(mun, '', 'matricula_2020_21'), m(mun, '', 'matricula_2025_26')
    return [NOMBRE[mun], f0(a), f0(b), f'{b - a:+,}', var(a, b) if a else 'n. a.'], a, b


t1, sa, sb = [COLS], 0, 0
for mun in RIVIERA:
    f, a, b = fila_mat(mun); t1.append(f); sa += a; sb += b
t1.append(['Riviera Maya, los tres municipios', f0(sa), f0(sb), f'{sb - sa:+,}', var(sa, sb)])
escribe('t1_matricula_riviera.tsv', t1)
t2 = [COLS] + [fila_mat(mun)[0] for mun in ('Benito Juárez', 'Cozumel', 'Isla Mujeres')]
escribe('t2_matricula_comparacion.tsv', t2)
cifra('matricula_riviera_2020', f0(sa)); cifra('matricula_riviera_2025', f0(sb))
cifra('var_matricula_riviera', var(sa, sb).replace(' %', '%').split('.')[0] + '%')   # 91%: titular y bajada
cifra('var_matricula_riviera_1d', var(sa, sb))
for mun in ('Solidaridad', 'Benito Juárez', 'Puerto Morelos', 'Cozumel', 'Tulum'):
    cifra(f'mat_{mun}_2020', f0(m(mun, '', 'matricula_2020_21'))); cifra(f'mat_{mun}_2025', f0(m(mun, '', 'matricula_2025_26')))
cifra('var_pdc', f"{(m('Solidaridad','','matricula_2025_26') / m('Solidaridad','','matricula_2020_21') - 1) * 100:.0f}%")
cifra('var_bj', var(m('Benito Juárez', '', 'matricula_2020_21'), m('Benito Juárez', '', 'matricula_2025_26')))
cifra('var_cozumel', var(m('Cozumel', '', 'matricula_2020_21'), m('Cozumel', '', 'matricula_2025_26')))
NIVELES = [('técnico superior universitario', ['TÉCNICO SUPERIOR']),
           ('licenciatura', ['LICENCIATURA UNIVERSITARIA Y TECNOLÓGICA', 'LICENCIATURA EN EDUCACIÓN NORMAL']),
           ('especialidad', ['ESPECIALIDAD']), ('maestría', ['MAESTRÍA']), ('doctorado', ['DOCTORADO'])]
tot_niv = [0, 0]
for nom, nivs in NIVELES:
    a = sum(m(mu, n, 'matricula_2020_21') for mu in RIVIERA for n in nivs)
    b = sum(m(mu, n, 'matricula_2025_26') for mu in RIVIERA for n in nivs)
    tot_niv[0] += a; tot_niv[1] += b
    cifra(f'niv_{nom}_2020', f0(a)); cifra(f'niv_{nom}_2025', f0(b))
    if a:
        cifra(f'niv_{nom}_var', var(a, b))
if tot_niv != [sa, sb]:
    sys.exit('ABORTA los niveles no suman la matrícula de la Riviera')
cifra('var_maestria_redondo', f"{round((sum(m(mu,'MAESTRÍA','matricula_2025_26') for mu in RIVIERA) / sum(m(mu,'MAESTRÍA','matricula_2020_21') for mu in RIVIERA) - 1) * 100)}%")

# ---------- solicitudes, lugares y primer ingreso (ANUIES, filtros de demanda_oferta.py) ----------
EXCL = {'sin convocatoria', 'solicitudes = lugares'}
todos = lee('anuies_norte_demanda_programa_ciclo.csv')
pc = [r for r in todos if r['calidad'] not in EXCL]
cifra('excluidos_sol_eq_lug', f0(sum(r['calidad'] == 'solicitudes = lugares' for r in todos)))
K = ['solicitudes', 'lugares', 'nuevo_ingreso', 'no_admitidos', 'lugares_sin_cubrir']


def suma(filtro, clave):
    d = defaultdict(lambda: [0] * 5)
    for r in pc:
        if filtro(r):
            for i, k in enumerate(K):
                d[clave(r)][i] += int(r[k])
    return d


def fila_dem(rot, v):
    s, l, n, na, lv = v
    return [rot, f0(l), f0(s), f0(n), f0(na), pct(na, s), f0(lv), pct(lv, l)]


# Rótulos del 3-dic-2026 (Fernando): la ANUIES no registra admitidos; no_admitidos = solicitudes - nuevo ingreso.
CD = ['Lugares ofrecidos', 'Solicitudes', 'Primer ingreso', 'Solicitudes que no terminaron en inscripción',
      '% que no terminaron en inscripción', 'Lugares de nuevo ingreso sin cubrir', '% de lugares sin cubrir']
riv = lambda r: r['municipio'] in RIVIERA
can = lambda r: r['municipio'] == 'Benito Juárez'
ciclos = suma(riv, lambda r: r['ciclo'])
t3, tot = [['Ciclo'] + CD], [0] * 5
for c in sorted(ciclos):
    t3.append(fila_dem(c, ciclos[c])); tot = [a + b for a, b in zip(tot, ciclos[c])]
t3.append(fila_dem('Suma de los seis ciclos', tot))
escribe('t3_solicitudes_riviera_ciclo.tsv', t3)
R6 = tot
cifra('riv_pct_sin_cubrir_6', pct(R6[4], R6[1])); cifra('riv_pct_no_adm_6', pct(R6[3], R6[0]))
cifra('riv_no_adm_2020', pct(ciclos['2020-2021'][3], ciclos['2020-2021'][0]))
cifra('riv_no_adm_2025', pct(ciclos['2025-2026'][3], ciclos['2025-2026'][0]))
cifra('riv_sin_cubrir_2025', pct(ciclos['2025-2026'][4], ciclos['2025-2026'][1]))
cifra('riv_no_adm_abs_2020', f0(ciclos['2020-2021'][3]))
inst20 = defaultdict(int)
for r in pc:
    if riv(r) and r['ciclo'] == '2020-2021':
        inst20[r['institucion']] += int(r['no_admitidos'])
cifra('riv_una_inst_2020', f0(max(inst20.values())))
for c in sorted(ciclos):   # serie anual (corrección del 3-dic-2026: la sección abre con 2025-2026 y la serie)
    cifra(f'riv_no_adm_{c[:4]}', pct(ciclos[c][3], ciclos[c][0])); cifra(f'riv_sin_cubrir_{c[:4]}', pct(ciclos[c][4], ciclos[c][1]))


def tabla_campos(filtro, nombre):
    d = suma(filtro, lambda r: r['campo_amplio'])
    t, tt = [['Campo amplio de formación'] + CD], [0] * 5
    for c in sorted(d):
        t.append(fila_dem(c, d[c])); tt = [a + b for a, b in zip(tt, d[c])]
    t.append(fila_dem('Suma de los nueve campos', tt))
    if len(d) != 9:
        sys.exit(f'ABORTA {nombre}: se esperaban nueve campos y hay {len(d)}')
    escribe(nombre, t)
    return d, tt


dr, tr = tabla_campos(riv, 't4_solicitudes_riviera_campo.tsv')
if tr != R6:
    sys.exit('ABORTA la tabla por campo de la Riviera no suma lo mismo que la tabla por ciclo')
dc, tc = tabla_campos(can, 't5_solicitudes_cancun_campo.tsv')
AN, AH, CS, CN = 'Administración y negocios', 'Artes y humanidades', 'Ciencias sociales y derecho', 'Ciencias naturales, matemáticas y estadística'
cifra('riv_an_sin_cubrir', f0(dr[AN][4])); cifra('riv_an_pct_no_adm', pct(dr[AN][3], dr[AN][0])); cifra('riv_an_pct_sin', pct(dr[AN][4], dr[AN][1]))
cifra('riv_an_no_adm', f0(dr[AN][3]))
cifra('riv_ah_pct_sin', pct(dr[AH][4], dr[AH][1])); cifra('riv_ah_sin', f0(dr[AH][4])); cifra('riv_ah_lug', f0(dr[AH][1]))
cifra('riv_cs_no_adm', f0(dr[CS][3])); cifra('riv_cs_sin', f0(dr[CS][4]))
if max(dr, key=lambda c: dr[c][4]) != AN or max(dr, key=lambda c: dr[c][3]) != AN:
    sys.exit('ABORTA Administración y negocios ya no es el campo con más lugares sin cubrir y más solicitudes no admitidas')
cifra('can_pct_no_adm_6', pct(tc[3], tc[0])); cifra('can_pct_sin_6', pct(tc[4], tc[1]))
cifra('can_an_sin', f0(dc[AN][4])); cifra('can_cs_sin', f0(dc[CS][4])); cifra('can_cn_pct_sin', pct(dc[CN][4], dc[CN][1]))
# Enfermería, oferta pública (sólo la UAEQROO en Benito Juárez) y la Ingeniería en Datos de la Universidad del Caribe
enf = [r for r in pc if r['sostenimiento'] == 'PÚBLICO' and 'ENFERMER' in r['programa'].upper()]
if {r['municipio'] for r in enf} != {'Benito Juárez'} or sorted(r['ciclo'] for r in enf) != ['2024-2025', '2025-2026']:
    sys.exit('ABORTA la oferta pública de Enfermería no es la esperada')
cifra('enf_pub_pct', f"{round(sum(int(r['no_admitidos']) for r in enf) / sum(int(r['solicitudes']) for r in enf) * 100)}%")
dat = [r for r in pc if r['programa'] == 'INGENIERÍA EN DATOS E INTELIGENCIA ORGANIZACIONAL' and r['municipio'] == 'Benito Juárez']
if len(dat) != 6 or not all(int(r['lugares_sin_cubrir']) > 0 for r in dat):
    sys.exit('ABORTA Ingeniería en Datos: se esperaban seis ciclos con lugares sin cubrir')
cifra('datos_sin', f0(sum(int(r['lugares_sin_cubrir']) for r in dat))); cifra('datos_lug', f0(sum(int(r['lugares']) for r in dat)))
pub = suma(lambda r: r['sostenimiento'] == 'PÚBLICO', lambda r: r['ciclo'])
cifra('pub_2020', f"{round(pub['2020-2021'][3] / pub['2020-2021'][0] * 100)}%"); cifra('pub_2025', f"{round(pub['2025-2026'][3] / pub['2025-2026'][0] * 100)}%")

# ---------- ENOE: profesionistas de Cancún y del país ----------
comp = {(r['universo'], r['campo']): r for r in lee('enoe_comparativo_cancun_nacional_campo_amplio.csv')}
can_lic = {r['campo_amplio']: r for r in lee('enoe_cancun_campo_amplio_lic_o_mas.csv')}
nac_lic = {r['campo']: r for r in lee('enoe_nacional_lic_campo_amplio.csv')}
L, H30 = 'licenciatura o más', 'ocupados 30 h o más, ingreso positivo (IMCO)'
pesos = lambda x: f'${float(x):,.0f}'
# Corrección del 3-dic-2026 (Fernando): medianas en pesos del tercer trimestre de 2026 (enoe_ingreso_real.py del VPS:
# cada ingreso deflactado con el INPC promedio de su trimestre antes de la mediana); mediana de Cancún suprimida con
# menos de 30 casos con ingreso («n < 30»); fuera la fila «No especificado». Antes de usar las reales se comprueba que
# la mediana nominal de ese script reproduce, grupo por grupo, la de enoe_comparativo.py y enoe_enfermeria.py.
MIN_N = 30
REAL = {(r['universo'], r['ambito'], r['grupo']): r for r in lee('enoe_ingreso_real_2026t3.csv')}
U_REAL = {L: 'licenciatura o más', H30: 'ocupados 30 h o más, ingreso positivo'}
cot = 0
for (u, c), r in comp.items():
    g = 'Todos los campos' if c == 'TOTAL' else c
    for amb, pre in (('Cancún', 'cancun'), ('Nacional', 'nacional')):
        x = REAL[(U_REAL[u], amb, g)]
        if float(x['mediana_nominal']) != float(r[f'{pre}_ingreso_mensual_mediana']) or int(x['casos_con_ingreso']) != int(float(r[f'{pre}_casos_con_ingreso'])):
            sys.exit(f'ABORTA la mediana nominal de enoe_ingreso_real.py no reproduce la publicada: {u} · {amb} · {g}')
        cot += 1
real = lambda u, amb, g: int(REAL[(U_REAL[u], amb, g)]['mediana_pesos_2026t3'])
n_can = lambda u, g: int(REAL[(U_REAL[u], 'Cancún', g)]['casos_con_ingreso'])
t6 = [['Campo amplio de formación', 'Casos en muestra, Cancún', 'Casos con ingreso declarado, Cancún',
       'Ingreso mensual mediano, Cancún', 'Ingreso mensual mediano, nacional', 'Tasa de ocupación, Cancún',
       'Informalidad, Cancún', 'Informalidad, nacional', 'Sin monto de ingreso, Cancún', 'Menos de 100 casos con ingreso']]
orden = [k for (u, k) in comp if u == L and k not in ('TOTAL', 'No especificado')]
if len(orden) != 10:
    sys.exit('ABORTA se esperaban diez campos especificados')
for c in orden + ['TOTAL']:
    r = comp[(L, c)]
    g = 'Todos los campos' if c == 'TOTAL' else c
    cl = can_lic['Total licenciatura o más' if c == 'TOTAL' else c]
    nl = nac_lic['TOTAL' if c == 'TOTAL' else c]
    t6.append([g, f0(float(r['cancun_casos_muestra'])), f0(float(r['cancun_casos_con_ingreso'])),
               pesos(real(L, 'Cancún', g)) if n_can(L, g) >= MIN_N else 'n < 30', pesos(real(L, 'Nacional', g)),
               f"{float(cl['tasa_ocupacion']) * 100:.1f} %", f"{float(cl['tasa_informalidad']) * 100:.1f} %",
               f"{float(nl['tasa_informalidad_pct']):.1f} %", f"{float(r['cancun_pct_ocupados_sin_monto_declarado']):.1f} %",
               'sí' if r['cancun_ingreso_menos_de_100_casos'] == 'True' else 'no'])
escribe('t6_enoe_profesionistas_cancun.tsv', t6)
cifra('no_espec_casos', f0(float(comp[(L, 'No especificado')]['cancun_casos_muestra'])))
cifra('suprimidas_n30', f0(sum(n_can(L, c) < MIN_N for c in orden)))
T = can_lic['Total licenciatura o más']
cifra('can_ocup', f"{float(T['tasa_ocupacion']) * 100:.1f}%"); cifra('can_inf', f"{float(T['tasa_informalidad']) * 100:.1f}%")
cifra('nac_inf', f"{float(nac_lic['TOTAL']['tasa_informalidad_pct']):.1f}%")
cifra('med_can', pesos(real(L, 'Cancún', 'Todos los campos'))); cifra('med_nac', pesos(real(L, 'Nacional', 'Todos los campos')))
cifra('med30_can', pesos(real(H30, 'Cancún', 'Todos los campos'))); cifra('med30_nac', pesos(real(H30, 'Nacional', 'Todos los campos')))
# «El campo con mayor diferencia frente al país», con jornada de 30 horas o más: cociente de las medianas reales entre
# los campos especificados con 30 casos o más con ingreso en Cancún. Lo dice el cálculo, no se elige.
cand = [c for c in orden if n_can(H30, c) >= MIN_N]
mayor = max(cand, key=lambda c: real(H30, 'Cancún', c) / real(H30, 'Nacional', c))
if mayor != AH:
    sys.exit(f'ABORTA el campo con mayor diferencia frente al país ya no es Artes y humanidades: {mayor}')
if max(cand, key=lambda c: real(H30, 'Cancún', c) - real(H30, 'Nacional', c)) != AH:
    sys.exit('ABORTA en pesos de diferencia el mayor no es Artes y humanidades')
cifra('med30_ah_can', pesos(real(H30, 'Cancún', AH))); cifra('med30_ah_nac', pesos(real(H30, 'Nacional', AH)))
cifra('med30_serv_can', pesos(real(H30, 'Cancún', 'Servicios'))); cifra('med30_serv_nac', pesos(real(H30, 'Nacional', 'Servicios')))
inpc_t = {r['periodo']: r for r in lee('inpc_trimestral_enoe_2024t4_2026t3.csv')}
cifra('inpc_2026t3', f"{float(inpc_t['2026T3']['inpc_promedio_trimestre']):.4f}")
cifra('sin_monto', f"{round(float(T['pct_sin_ingreso_declarado']) * 100)}%")
cifra('no_espec', f"{round(float(T['pct_ingreso_no_especificado']) * 100)}%"); cifra('solo_rango', f"{round(float(T['pct_solo_rango_salario_minimo']) * 100)}%")
enf_e = {(r['ambito'], r['version']): r for r in lee('enoe_enfermeria_cancun_nacional.csv')}
E = enf_e[('Cancún', 'licenciatura o más')]
cifra('enf_ocup', f"{E['tasa_ocupacion_pct']}%"); cifra('enf_inf', f"{E['tasa_informalidad_pct']}%")
cifra('enf_inf_nac', f"{enf_e[('Nacional', 'licenciatura o más')]['tasa_informalidad_pct']}%")
cifra('enf_30h', f"{enf_e[('Cancún', 'ocupados 30 h o más, ingreso positivo')]['pct_ocupados_con_30h_o_mas']}%")
RE = REAL[('licenciatura o más', 'Cancún', 'Enfermería')]
if float(RE['mediana_nominal']) != float(E['ingreso_mensual_mediana']) or int(RE['casos_con_ingreso']) != int(float(E['casos_con_ingreso'])):
    sys.exit('ABORTA la mediana nominal de Enfermería en enoe_ingreso_real.py no reproduce la de enoe_enfermeria.py')
cifra('enf_med', pesos(RE['mediana_pesos_2026t3'])); cifra('enf_casos_ing', E['casos_con_ingreso'])
print(f'medianas nominales cotejadas: {cot + 1} de {cot + 1}')
det = lee('enoe_cancun_campo_detallado_lic_o_mas.csv')
gen = sum(int(r['casos_muestra']) for r in det if r['campo_detallado'] == 'Enfermería general y obstetricia')
esp = sum(int(r['casos_muestra']) for r in det if 'enfermería' in r['campo_detallado'].lower() and r['campo_detallado'] != 'Enfermería general y obstetricia')
if gen + esp != int(E['casos_muestra']):
    sys.exit('ABORTA los casos de enfermería no suman')
cifra('enf_gen', f0(gen)); cifra('enf_esp', f0(esp))

# ---------- exposición a la IA generativa (OIT 2025 sobre la ENOE de Cancún) ----------
niv = {r['nivel_exposicion_oit']: r for r in lee('ia_exposicion_cancun_niveles.csv')}
g4, g3 = niv['Exposed: Gradient 4'], niv['Exposed: Gradient 3']
cifra('ia_g4', g4['pct_ocupados'] + '%'); cifra('ia_g3', g3['pct_ocupados'] + '%')
cifra('ia_alta', f"{float(g4['pct_ocupados']) + float(g3['pct_ocupados']):.1f}%")
cifra('ia_personas', f"{round((float(g4['ocupados_prom_8t']) + float(g3['ocupados_prom_8t'])) / 100) * 100:,}")
cifra('ia_no_exp', niv['Not Exposed']['pct_ocupados'] + '%')
top = [r for r in lee('ia_exposicion_cancun_top20_niveles_altos.csv') if int(r['casos']) >= 100]
GR = {'Exposed: Gradient 4': '4', 'Exposed: Gradient 3': '3', 'Exposed: Gradient 2': '2'}
t7 = [['Ocupación (SINCO 2019)', 'Casos en muestra', 'Ocupados, promedio de ocho trimestres', 'Ocupados en los gradientes 3 y 4',
       'Gradiente predominante']]
for r in sorted(top, key=lambda r: -float(r['ocupados_niveles_altos'])):
    t7.append([r['ocupacion_sinco2019'], f0(int(r['casos'])), f0(float(r['ocupados_prom_8t'])), f0(float(r['ocupados_niveles_altos'])),
               GR[r['nivel_predominante']]])
escribe('t7_ia_ocupaciones_cancun.tsv', t7)

# ---------- DENUE: establecimientos ----------
den = {(r['municipio'], r['scian3']): r for r in lee('denue_cortes_scian3_municipio.csv')}
CE = ['Municipio', 'Noviembre de 2022', 'Noviembre de 2024', 'Noviembre de 2026', 'Variación 2022-2026', 'Variación %']


def fila_den(mun):
    r = den[(mun, 'TOTAL')]
    v = [int(r[k]) for k in ('est_2022_11', 'est_2024_11', 'est_2026_11')]
    return [NOMBRE[mun]] + [f0(x) for x in v] + [f'{v[2] - v[0]:+,}', var(v[0], v[2])], v


t8, s8 = [CE], [0, 0, 0]
for mun in RIVIERA:
    f, v = fila_den(mun); t8.append(f); s8 = [a + b for a, b in zip(s8, v)]
t8.append(['Riviera Maya, los tres municipios'] + [f0(x) for x in s8] + [f'{s8[2] - s8[0]:+,}', var(s8[0], s8[2])])
escribe('t8_establecimientos_riviera.tsv', t8)
escribe('t9_establecimientos_comparacion.tsv', [CE] + [fila_den(mun)[0] for mun in ('Benito Juárez', 'Cozumel', 'Isla Mujeres')])
for mun in ('Solidaridad', 'Tulum', 'Puerto Morelos'):
    r = den[(mun, 'TOTAL')]
    cifra(f'den_{mun}_2022', f0(int(r['est_2022_11']))); cifra(f'den_{mun}_2026', f0(int(r['est_2026_11'])))
    cifra(f'den_{mun}_var', f"{float(r['var_pct_2022_2026']):.1f}%")
cifra('den_bj_var', f"{abs(float(den[('Benito Juárez', 'TOTAL')]['var_pct_2022_2026'])):.1f}%")
est = {(r['municipio'], r['scian3'], r['estrato']): r for r in lee('denue_cortes_scian3_estrato.csv')}
E51, E251 = '51 a 100 personas', '251 y más personas'
for nom, muns in (('riv', RIVIERA), ('can', ['Benito Juárez'])):
    for e, k in ((E51, '51'), (E251, '251')):
        for c in ('est_2022_11', 'est_2024_11', 'est_2026_11'):
            cifra(f'{nom}_{k}_{c[4:8]}', f0(sum(int(est[(mu, 'TOTAL', e)][c]) for mu in muns)))
S6 = 'Total 6 municipios'
for e, k in ((E251, '251'), (E51, '51')):
    cifra(f'seis_{k}_2022', f0(int(est[(S6, 'TOTAL', e)]['est_2022_11']))); cifra(f'seis_{k}_2026', f0(int(est[(S6, 'TOTAL', e)]['est_2026_11'])))
cifra('seis_11_30_var', f"{float(est[(S6, 'TOTAL', '11 a 30 personas')]['var_pct_2022_2026']):.1f}%")
for sc, e, k in (('721', E251, 'hot251'), ('561', E51, 'apo51'), ('561', E251, 'apo251'), ('611', E51, 'edu51')):
    cifra(f'{k}_2022', f0(int(est[(S6, sc, e)]['est_2022_11']))); cifra(f'{k}_2026', f0(int(est[(S6, sc, e)]['est_2026_11'])))
mz = {r['estrato_2022']: r for r in lee('denue_estratos_matriz_2022_2026.csv') if r['ambito'] == 'Todos los subsectores'}
ORD = ['0 a 5 personas', '6 a 10 personas', '11 a 30 personas', '31 a 50 personas', E51, '101 a 250 personas', E251]
bajaron = sum(int(mz[a][b]) for i, a in enumerate(ORD) for b in ORD[:i])
subieron = sum(int(mz[a][b]) for i, a in enumerate(ORD) for b in ORD[i + 1:])
cifra('bajaron', f0(bajaron)); cifra('subieron', f0(subieron))

escribe('cifras_prosa.tsv', [['clave', 'valor']] + [list(c) for c in CIFRAS])
print(f'{len(CIFRAS)} cifras de prosa; tablas t1 a t9')
