# Planos automáticos CYPECAD

Arma los planos de entrega (A1, 1:50, rótulo propio) en AutoCAD a partir de los DWG que exporta
CYPECAD. Agentes de una sola tarea; un revisor maestro verifica todo y contrasta con la memoria.

## Reglas no negociables

1. **Integridad:** lo exportado por CYPE no se altera. Solo se copia, mueve o refleja (rígido).
   El revisor compara cada entidad contra su DWG original (texto, valor de cota, geometría).
2. **Orden y lógica:** numeración ascendente, pisos en orden, estilos y capas del estándar.
3. **Nada fuera de lo pactado:** cada agente escribe solo en sus capas (`config/catalogos/capas.yaml`).

Nunca se modifican los DWG originales ni las entregas: se trabaja sobre copias y el resultado
queda en `<proyecto>\PLANOS-IA\<fecha>\` (DXF, DWG, `reporte.html`, `reporte.json`).

## Instalación (una vez por PC)

1. Requisitos: Windows, AutoCAD (probado 2021), Python 3.12 y, para el orquestador, Claude Code
   (app de escritorio de Claude o terminal) con la cuenta de ese PC.
2. Clonar el repositorio y ejecutar `instalar.bat`: crea el entorno, instala dependencias, corre
   las pruebas e instala la skill `/planos` de Claude Code en `%USERPROFILE%\.claude\skills\planos`.
3. Ajustar `config\local.yaml` (ruta de accoreconsole, carpeta de proyectos, datos fijos del rótulo).

## Uso con Claude como orquestador (recomendado)

Abrir Claude Code (en cualquier carpeta), iniciar sesión con la cuenta de Claude y escribir:

```
/planos EST-0390
```

Claude corre el análisis, mira las plantas en duda, pregunta solo lo que es del usuario
(numeración de ejes siempre, datos del rótulo, orientación de viguetas), genera, renderiza las
hojas y las revisa contra las reglas y la entrega de referencia (EST-0386 E6/E7), ajusta las
respuestas si hace falta y entrega un resumen. Usa el plan de la cuenta de Claude; no necesita
clave de la API. Claude **no dibuja**: solo cambia las respuestas de la solicitud; el dibujo lo
hacen los agentes y el maestro coordinador verifica la integridad.

Línea de comandos que usa (responde JSON; también sirve a mano):

```
venv\Scripts\python.exe planos_cli.py estado
venv\Scripts\python.exe planos_cli.py proyectos 0390
venv\Scripts\python.exe planos_cli.py analizar "<carpeta>" --imagenes <dir> --borrador <dir>\solicitud.json
venv\Scripts\python.exe planos_cli.py generar --solicitud <dir>\solicitud.json
venv\Scripts\python.exe planos_cli.py renderizar "<plano.dwg>" --salida <dir> [--hojas 1,3]
```

El procedimiento del orquestador está en `orquestador/SKILL.plantilla.md` (si se cambia, volver
a correr `instalar.bat` o `python herramientas\instalar_skill.py`).

## Uso sin Claude (interfaz en Chrome)

1. `iniciar.bat` → se abre Chrome en `http://127.0.0.1:8766`.
2. Elegir la carpeta EST-XXXX → **Analizar** → completar rótulo, numeración de ejes y placa
   aligerada (propuesta desde la tabla de losa de CYPE) → **Generar planos**.

## Agentes (en orden)

| Agente | Tarea |
|---|---|
| inventario | Convierte copias de los DWG y clasifica cada marco de CYPE |
| memoria | Lee los parámetros de la memoria de cálculo |
| planta_cimentacion | Toma la planta de cimentación sin las vigas de CYPE |
| vigas_cimentacion | Copia las V-0xx por columna común (exige coincidencia de 1 mm) |
| zapatas | Completa el contorno (solo cuadrada/rectangular) y achura AR-CONC 0.003 |
| cotas_cimentacion | Acota cada zapata en ambos sentidos sin montarse |
| plantas | Toma las plantas estructurales por nivel |
| placa_aligerada | Dibuja y acota viguetas por paño (estilo pequeño) |
| achurado_columnas | Rellena las columnas en planta (SOLID, ACHURADO FUERTE) |
| ejes | Ejes por columnas, numeración pedida al usuario, prima si < 1 m, cotas |
| titulos | "PLANTA ESTRUCTURAL / nivel / 1:50" |
| despiece_zapatas | Separa los despieces de zapata en orden |
| despiece_vcim | Refleja solo el croquis (columna hacia arriba); avisa si falta |
| despiece_columnas | Vista YY, sección arriba y título abajo; una sección por cada armado distinto |
| despiece_escaleras | Detalle completo de cada escalera, sin su recuadro ni la tabla de acero |
| diagramador_vigas | Pórticos por piso y número; nombre junto al primer eje; elimina siempre las vigas metálicas (solo en despieces, no en plantas) |
| cuadro_especificaciones | Cuadro desde la memoria; lo que falte queda PENDIENTE |
| compaginador | Acomoda en hojas (cimentación, plantas, vigas) |
| rotulos | Marco, rótulo, numeración E1..En, doble firma en cimentación |
| revisor_maestro | Integridad, reglas, memoria, completitud |

Si a un agente le falta un insumo, no se detiene la corrida: queda en el reporte.

## Analista (IA) y decisiones pendientes

Antes de generar, el **analista** revisa el proyecto y propone respuestas a las decisiones de
criterio que el algoritmo no toma solo (p. ej. un nivel que aparece en dos plantas, un marco
exportado a otra escala) y sugiere la orientación de viguetas por nivel. La interfaz muestra
"Análisis y decisiones pendientes": la opción recomendada viene marcada, con su justificación y
quién la recomienda (IA o regla); **usted confirma o cambia**. El reporte deja escrito quién
decidió cada cosa.

- Con clave de Claude en `.env` (`ANTHROPIC_API_KEY`), el analista usa Claude (`claude-opus-5-5`):
  lee el expediente y las imágenes de las plantas y responde en un formato estructurado. Solo
  puede elegir entre las opciones dadas; una opción inventada se descarta.
- Sin clave, o si la API falla, se usa el análisis por reglas (recomendación conservadora: no
  descartar nada) y la interfaz lo indica. La corrida nunca se detiene por la IA.
- La IA nunca dibuja ni modifica datos de CYPE: lo que decide el usuario pasa por los agentes,
  el maestro coordinador y el verificador de integridad.

## Maestro coordinador

Los agentes no corren solos: el **maestro coordinador** los ejecuta uno por uno.
- Cada agente trabaja dentro de su propio "paso" del dibujo (todo queda en un diario).
- Después de cada agente verifica la integridad contra los DWG de CYPE.
- Si un agente altera datos de CYPE, escribe donde no debe o se cae a mitad de trabajo,
  **deshace exactamente lo que hizo ese agente** (dibujo y estado) y sigue con los demás.
- Los agentes que dependen de uno revertido no se ejecutan, y el reporte dice por qué.
- Al final, el **revisor maestro** hace la revisión completa (integridad, rótulos, memoria,
  completitud) y se verifica el DWG que guardó AutoCAD.

## Despiece de columnas y escaleras

Las columnas van como en las entregas de EST-0377 y EST-0386: una al lado de la otra, con la base a la
misma altura, solo la vista YY con sus niveles y barras, la sección arriba y el título abajo.

- **Secciones.** CYPE repite la sección en cada piso. Va una por cada armado distinto (barras,
  estribos o medidas). Si solo hay una, va sin título; si hay varias, llevan "Sección B-B" y sus marcas
  de corte. El corte dentro de la zapata solo se usa si ese armado no está en el resto de la columna.
- **Traslapos.** Un corte en la zona de traslapo muestra barras repetidas (14#5 se ve como 21#5): no va.
  Se reconoce sumando las barras que CYPE dibuja al lado del alzado; si la suma no da igual a la que
  escribió CYPE en la sección, no se descarta nada.
- **Estribos.** Si el alzado tiene varias separaciones, el título lo aclara.
- **Niveles.** Si el nombre del nivel y su cota no dicen lo mismo, van los dos y el reporte lo avisa: se
  corrige en CYPE, el programa no cambia datos.
- **Varios DWG.** Se elige columna por columna el despiece más reciente.
- **Otra escala.** Un marco de columnas exportado a otra escala sale en el análisis como decisión.
- La base sobre la zapata (concreto ciclópeo, terreno) no la exporta CYPE: es un detalle típico pendiente.

De las escaleras se lleva todo el detalle de CYPE. Si CYPE no las exportó, el reporte lo dice.

## Despiece de vigas

De corrido por piso y en orden de pórtico (un piso empieza donde termina el anterior); cada fila alineada por el eje de las vigas (viga y cotas
a la misma altura), separación de 0.3 m entre filas. Si una fila no cabe, se adelanta un pórtico
del mismo piso. Las vigas metálicas se eliminan siempre de los despieces (no de las plantas).
El STRETCH (estirar en altura) existe y solo puede alargar líneas verticales de referencia;
CYPE ya entrega los alzados casi sin franjas vacías, así que la compactación posible es pequeña.

## Plantilla de dibujo

El aspecto del plano (capas, colores, tipos y grosores de línea, estilos de texto y de cota) sale
de la plantilla del usuario `EST-0000-PLANTILLA.dwg`. Como el DWG pesa mucho y no va en git, se
extrae una vez a `config/catalogos/plantilla.yaml` (que sí va en git):

```
python herramientas\extraer_plantilla.py [ruta de la plantilla]
```

Volver a correrlo cuando cambie la plantilla. Las capas propias del programa que no existen en
la plantilla toman el color de su equivalente (p. ej. VIGUETAS como VIG_CARAS).

## Reglas e inspector

`config/catalogos/reglas.yaml` es la lista de todo lo acordado con el usuario y la definición
de "listo". Cada regla automática tiene su verificación en `backend/planos/core/servicios/reglas/`
(una clase por regla). El **inspector de reglas** corre al final de cada generación, sobre el plano
ya guardado, y mide el dibujo, no lo que dicen los agentes. Si falla una regla de severidad
`error`, el plano queda **no entregable**. Las reglas `visual` las revisa el orquestador hoja por
hoja. Una prueba exige que toda regla automática tenga su verificación, y cada error que reporte
el usuario se agrega como regla y como prueba (`tests/test_reglas.py`).

## Pruebas

- `python -m pytest` — pruebas unitarias y de arquitectura (no necesitan AutoCAD).
- `python herramientas\prueba_punta_a_punta.py --salida <carpeta> 0377 0386 ...` — prueba con
  proyectos reales por la misma línea de comandos que usa Claude. Verifica que se pida la
  numeración de ejes, que se rechace una solicitud sin ella, integridad, hojas E1..En, doble
  firma, DWG/DXF escritos, sin capas basura, la vista de la hoja 1 y que **la carpeta del
  proyecto quede intacta** (mismos archivos, tamaño y fecha). Escribe solo en `--salida`.

El programa nunca escribe dentro de la carpeta de proyectos salvo en `<proyecto>\PLANOS-IA`
(lo impide `GuardiaRutas`, no solo la instrucción a Claude).

## Arquitectura

```
backend/planos/
  core/        tipos (enums), modelos, contratos (interfaces), servicios puros  ← no depende de nadie
  agentes/     una tarea cada uno; solo usan contratos del núcleo
  casos_uso/   analizar, generar (maestro coordinador), renderizar hojas
  infraestructura/  ezdxf, AutoCAD (accoreconsole), PDF, YAML, reportes, analistas
  composicion/ raíz de composición (único lugar que elige implementaciones)
  aplicacion/  fachada compartida por web y consola (solicitud, plantilla, resúmenes)
  api/         entrega web: FastAPI (esquemas, rutas, trabajos en segundo plano)
  cli/         entrega de consola: un comando por clase, salida JSON (la usa Claude Code)
frontend/      index.html, css/, js/ (separados)
orquestador/   procedimiento de la skill /planos (plantilla)
herramientas/  instalador de la skill
config/catalogos/  capas, estilos, hoja, rótulo, cuadro
tests/         reglas de arquitectura (una clase por archivo, capas) y lógica
```

Las pruebas de arquitectura hacen cumplir las dependencias: el núcleo no conoce a nadie; los
agentes y casos de uso solo usan contratos; la infraestructura no conoce agentes ni entregas;
la aplicación no conoce la infraestructura; la web y la consola no se conocen entre sí.
