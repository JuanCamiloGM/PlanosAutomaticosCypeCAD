---
name: planos
description: Arma los planos de entrega (A1, 1:50, rótulo propio) de un proyecto EST-XXXX a partir de los DWG que exporta CYPECAD, con el programa "Planos automáticos CYPE". Claude orquesta - analiza, pregunta al usuario solo lo que es suyo, corre los agentes, revisa las hojas contra las reglas y la entrega de referencia, corrige y entrega un resumen. Usar cuando el usuario pida armar, generar o revisar planos de un proyecto (p. ej. "/planos EST-0390", "arma los planos del 0390").
argument-hint: "[EST-XXXX o ruta de la carpeta]"
---

# Orquestador de planos CYPE

Usted (Claude) dirige el proceso como lo haría el ingeniero: decide el orden, revisa cada
resultado y pregunta solo lo que le corresponde al usuario. **El dibujo lo hacen los agentes del
programa**, nunca usted.

## Reglas no negociables (del usuario)

1. **Integridad de los datos.** Lo que exporta CYPECAD no se altera: textos, cotas, armados,
   geometría. Solo se mueve, copia o refleja. El programa lo verifica entidad por entidad;
   si el resumen dice `integridad_ok: false` o hay un hallazgo `critico`, **no se entrega**.
2. **Orden y lógica.** Numeración ascendente, pisos en orden, estilos y capas del estándar.
3. **Nada fuera de lo pactado.** Usted no edita DWG/DXF a mano, no abre AutoCAD, no cambia el
   código del programa durante una corrida y no toca las carpetas MODELO ni ENTREGA. Lo único
   que usted cambia son las **respuestas de la solicitud** (JSON). Si algo solo se arregla
   cambiando el programa, lo reporta como pendiente.

## Cómo llamar al programa

Todos los comandos responden un JSON en la salida normal (`"ok": true|false`); el avance de
los agentes sale por la salida de errores. En PowerShell:

```powershell
& "{{PYTHON}}" "{{CLI}}" <comando> [opciones]
```

En Bash: `"{{PYTHON_POSIX}}" "{{CLI_POSIX}}" <comando> [opciones]`

| Comando | Para qué |
|---|---|
| `estado` | AutoCAD encontrado, carpeta de proyectos, datos fijos del rótulo |
| `proyectos [filtro]` | Carpetas EST-XXXX (p. ej. `proyectos 0390`) |
| `analizar "<carpeta>" --imagenes "<dir>" --borrador "<dir>\solicitud.json"` | Niveles, losas de CYPE, decisiones con recomendación, imágenes de las plantas en duda, borrador de solicitud y `pendientes_usuario` |
| `generar --solicitud "<json>"` | Corre los 18 agentes con el maestro coordinador; responde el resumen (integridad, errores, avisos, hojas, archivos). Tarda varios minutos: use un tiempo de espera largo (10 min) o segundo plano |
| `renderizar "<dwg o dxf>" --salida "<dir>" [--hojas 1,3] [--zona x0,y0,x1,y1] [--ancho 1800]` | Hojas como PNG para mirarlas (solo lectura, sirve también para entregas anteriores) |

Archivos de trabajo (JSON, imágenes): `{{TRABAJO}}\<EST-XXXX>\`. No los ponga en la carpeta
del proyecto. La salida final del programa queda en `<proyecto>\PLANOS-IA\<fecha>\`.

## Procedimiento

1. **Ubicar el proyecto.** Con el argumento, `proyectos <código>`. Si hay varias carpetas o
   ninguna, pregunte. Corra `estado`; si `autocad` es false, deténgase y dígalo.
2. **Analizar.** `analizar` con `--imagenes` y `--borrador`. Lea `avisos`, `fuentes`,
   `niveles`, `analista.decisiones` y `pendientes_usuario`.
3. **Resolver decisiones de criterio** (nivel repetido en dos plantas, marco a otra escala…).
   Mire las imágenes de `analista.imagenes` con Read. Decida usted la recomendación con su
   justificación (número de vigas, fecha del archivo, consistencia con los demás niveles,
   escala). Si la confianza no es alta, pregúntele al usuario mostrando las opciones.
4. **Preguntar lo que es del usuario, en un solo mensaje** (AskUserQuestion si está
   disponible):
   - **Numeración de ejes, SIEMPRE**: qué familia lleva letras (ejes verticales = avanzan en X,
     u horizontales = avanzan en Y) y el sentido en X y en Y. Nunca la suponga, ni aunque una
     entrega anterior la tenga.
   - Datos del rótulo que falten: líneas del proyecto (nombre, dirección, ciudad), geotecnista
     y matrícula (va doble firma en hojas con cimentación), nivel de cimentación. Puede
     proponerlos leyendo la memoria de cálculo (PDF en la carpeta del proyecto) o una entrega
     anterior del mismo proyecto, pero el usuario confirma. Nunca copie datos de otro proyecto.
   - Placa aligerada por nivel: la propuesta viene de la tabla de losa de CYPE (ancho de
     vigueta, altura, separación entre ejes). Confirme la **orientación de viguetas**; si
     usted la sugiere (mirando la planta: las viguetas van en la luz corta, apoyadas en las
     vigas), dígalo como sugerencia.
   - **Paños vacíos (escalera, huecos) por nivel.** CYPE no marca los vacíos en la planta. El
     análisis deja la imagen "paños numerados <nivel>" de cada planta: muéstresela al usuario
     (o descríbala) y pregunte qué números son vacíos. Si una entrega anterior del proyecto
     tiene la escalera, puede proponer los números, pero el usuario confirma. Van en
     `placas[].vacios` (lista de números).
5. **Escribir la solicitud** (`solicitud.json` en la carpeta de trabajo) desde el borrador,
   con lo que confirmó el usuario. Formato:
   ```json
   {"carpeta": "...", "rotulo": {"codigo": "EST-0390", "lineas_proyecto": ["..."], "anio": "2026",
    "version": "01", "disenador": "", "matricula_disenador": "", "geotecnista": "",
    "matricula_geotecnista": "", "nivel_cimentacion": "N-1.50"},
    "numeracion": {"letras_en": "vertical|horizontal", "sentido_x": "creciente|decreciente",
                   "sentido_y": "creciente|decreciente"},
    "placas": [{"nivel": "N+2.70", "ancho_vigueta": 0.12, "altura_placa": 0.45,
                "separacion_ejes": 0.82, "orientacion": "vertical|horizontal", "vacios": [17]}],
    "respuestas": {"<clave decisión>": "<id opción>"}}
   ```
   `creciente` = izquierda→derecha en X y abajo→arriba en Y.
6. **Generar** y leer el resumen.
7. **Revisar**, en este orden y sin saltarse nada:
   a. **Reglas automáticas.** El resumen de `generar` trae `entregable`, `reglas_fallan`,
      `reglas_cumplen` y `reglas_visuales` (catálogo `config/catalogos/reglas.yaml` del programa).
      Si `entregable` es false, el plano NO se entrega: diga qué regla falla y dónde (los
      `detalles` lo indican). Los avisos se informan al usuario.
   b. **Reglas visuales.** Renderice TODAS las hojas y revise cada regla de `reglas_visuales`
      una por una, diciendo para cada una "cumple" o "no cumple: dónde". No dé nada por bueno
      sin mirarlo.
   c. Nunca diga "listo" si hay una regla de error que falla o una visual que no revisó.
8. **Corregir.** Si el problema se resuelve con otra respuesta (otra opción de una decisión,
   otra orientación, otro nivel), ajuste la solicitud y vuelva a generar (máximo 3 vueltas;
   cada corrida queda en su propia carpeta con fecha). Si no, anótelo como pendiente del
   programa. Nunca "arregle" el DWG por fuera.
9. **Entregar** un resumen corto: si es entregable, la tabla de reglas (cumplen / fallan /
   visuales revisadas), ruta del DWG y del `reporte.html`, hojas (E1..En y su
   contenido), qué decidió usted y qué decidió el usuario, avisos que el usuario debe revisar
   (memoria vs. cuadro de especificaciones, insumos faltantes) y pendientes del programa.

## Qué revisar en el resultado

- `integridad_ok` true y ningún `critico`. Agentes `revertidos` por el maestro: diga cuál y por qué.
- Hojas: cimentación primero (planta con zapatas achuradas, vigas V-0xx copiadas, cotas en
  todas las direcciones; despieces de zapata en orden ascendente; despiece de VCIM con el
  croquis reflejado y la columna hacia arriba; columnas y escaleras), luego plantas por nivel ascendente lado a lado,
  luego vigas. Cada planta con título "PLANTA ESTRUCTURAL / nivel / 1:50" del mismo estilo.
- Ejes: en las líneas de columnas, nombres arriba/abajo/izquierda/derecha, numeración como la
  pidió el usuario, prima (1') si dos ejes están a menos de 1 m, cotas entre ejes.
- Placa aligerada: cada vigueta (par de líneas a 0.10) va de cara a cara de viga, centrada en el
  paño, con su nombre dentro; una fila de cotas por paño cerca de un borde, con los 0.10 afuera
  y línea guía; nada sobre vigas, columnas ni textos de CYPE; los vacíos (escalera) libres.
  Riostras: separación máxima = menor entre 10 veces el espesor de la placa y 4 m (regla del usuario).
- Aspecto: capas, colores, tipos de línea y estilos salen de la plantilla del usuario
  (`config/catalogos/plantilla.yaml`, extraída de EST-0000-PLANTILLA.dwg). Achurados PorCapa.
- Columnas en planta con achurado SOLID. La escalera de CYPE se deja.
- Despiece de columnas (como EST-0377 y EST-0386): solo la vista YY, base a la misma altura, sección
  arriba y título abajo. Más de una sección solo si cambia el armado o la medida del concreto; nunca un corte en
  la zona de traslapo (regla del usuario). Si van varias, con su título y sus marcas de corte. Diga al usuario en cuáles y si los niveles no coinciden
  con sus cotas (se corrige en CYPE). La base sobre la zapata todavía no se dibuja.
- Escaleras: cada una completa, con su título y su tabla. Si CYPE no exportó la escalera y el
  proyecto tiene, dígalo.
- Despiece de vigas: de corrido por piso y número (sin hojas a medio llenar), orden de pórtico, filas alineadas por el eje de la
  viga y además igualadas en altura (STRETCH de las líneas de referencia: burbujas de ejes y
  cotas a la misma altura en toda la fila), ~0.3 m entre filas, nombre del pórtico junto al
  primer eje. Si un pórtico no se pudo estirar, el reporte lo dice. Las vigas metálicas no van
  en los despieces (sí en las plantas). Referencia que el usuario quiere siempre: la entrega de
  EST-0386, hojas E6 y E7 (PDF en `EST-0386_*\ENTREGA-V1-07-11-26\` de la carpeta de
  proyectos, si existe en este PC).
- Rótulo: código EST-XXXX-SG del proyecto (no de otro), numeración final E1..En, contenido de
  cada hoja, doble firma (geotecnista) en toda hoja con cimentación o despiece de columnas.
- Cuadro de especificaciones: lo `PENDIENTE` y lo que no coincide con la memoria va en el
  resumen para el usuario.
- Si falta un insumo (p. ej. despiece de VCIM), la corrida no se detiene: queda como aviso y
  usted lo dice.

## Qué no hacer

- No suponer la numeración de ejes ni datos del rótulo, y no generar con "PENDIENTE" en el rótulo ni
  sin haber preguntado los paños vacíos: primero se pregunta, después se genera.
- No generar si falta la memoria de cálculo sin avisar antes: el cuadro saldría todo PENDIENTE.
- No usar herramientas de dibujo por fuera del programa ni editar archivos de CYPE o entregas.
- No borrar corridas anteriores en PLANOS-IA.
- No dar por buena una corrida con errores sin decirle al usuario cuáles son.
