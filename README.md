# Planos automáticos CYPECAD

Arma los planos de entrega (A1, escala 1:50, rótulo propio) en AutoCAD a partir de los DWG que exporta
CYPECAD, usando agentes pequeños de una sola tarea y un revisor maestro que contrasta contra la memoria de cálculo.

> Estado: en diseño. Por ahora solo existe el estándar de capas (`config/catalogos/capas.yaml`).

## Reglas no negociables

1. **Integridad:** el contenido exportado por CYPECAD no se altera. Moverlo, copiarlo, aplicarle mirror o extend
   está permitido, pero sus datos (textos, valores de cota, armados) deben quedar idénticos.
2. **Orden y lógica:** numeración ascendente, pisos en orden y el estilo de presentación actual.
3. **Nada fuera de lo pactado:** cada agente solo toca sus capas y su tarea.

Además, nunca se modifican los DWG originales ni las entregas: todo se trabaja sobre copias y el resultado
sale como un DWG nuevo con su reporte.

## Agentes previstos

| Agente | Tarea |
|---|---|
| inventario | Lee los DWG de CYPE y clasifica zapatas, VCIM, plantas y vigas `V-0xx` |
| zapatas | Completa el contorno (rectángulo o cuadrado) y achura con AR-CONC 0.003 en `ACHURADO FUERTE` |
| vigas_cimentacion | Copia las vigas `V-0xx` a la planta de zapatas usando una columna común como referencia |
| cotas_cimentacion | Acota las zapatas en todos los sentidos (capa `ACOTA`) |
| despiece_zapatas | Acomoda los despieces en el menor espacio, en orden ascendente |
| despiece_vcim | Aplica el mirror solo al croquis; si no hay despiece de VCIM, deja aviso y sigue |
| ejes | Ejes por columnas, nombres en los cuatro lados y cotas entre ejes |
| plantas_placa | Título, nivel y escala de cada planta; placa aligerada con viguetas acotadas en estilo pequeño |
| diagramador_vigas | Filas de vigas alineadas arriba, misma altura (STRETCH) y etiqueta de pórtico junto al primer eje |
| cuadro_especificaciones | Llena el cuadro de parámetros de diseño con datos de la memoria de cálculo |
| rotulos | Crea las hojas, numera, llena código y datos, y pone doble firma en hojas de cimentación y columnas |
| revisor_maestro | Verifica la integridad, contrasta contra la memoria de cálculo y genera el reporte resumen |

## Requisitos de cada PC

- Windows con AutoCAD instalado y licenciado (se usa `accoreconsole.exe`; probado con AutoCAD 2021).
- Python 3.12.
- Una clave de la API de Claude en un archivo `.env` local (ver `.env.example`). **Nunca se sube al repositorio.**
