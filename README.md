# GSI Tests · app Android

Tests para el primer ejercicio del Cuerpo de **Gestión de Sistemas e Informática de la Administración del Estado** (GSI). Sigue el programa de 58 temas.

Funciona igual que la app de tests del A1 de Madrid (OposTIC): es una app web dentro de una app Android. Guarda cada respuesta, permite pausar y continuar los tests y puede hacer copia en Google Drive.

## Qué trae

| Pestaña | Tests |
|---|---|
| **Temas** | Test A, B y C de 30 preguntas por tema, sin preguntas repetidas entre ellos, más un test aleatorio y un test con las preguntas de exámenes oficiales de ese tema |
| **Grupos** | 22 grupos de temas afines y 4 áreas transversales (seguridad, bases de datos, redes y sistemas). Cada uno tiene 2 tests de 40 preguntas más un aleatorio |
| **Bloques** | 20 tests numerados de 50 preguntas por bloque, más uno aleatorio |
| **Exámenes** | 20 simulacros con el reparto del examen real (100 + 5 de reserva, 90 min, −1/3) y los exámenes oficiales de 2010, 2011, 2013, 2018, 2019, 2022, 2024 y 2025 con su plantilla |
| **A tu medida** | Test de falladas, test personalizado y preguntas marcadas (ver abajo) |

**A tu medida:**
- **Test de falladas:** se puede filtrar por bloque o por tema (las oficiales cuentan en su tema). Una pregunta sale de la lista al acertarla dos veces seguidas.
- **Test personalizado:** eliges temas, número de preguntas, penalización, tiempo y si quieres solo preguntas no vistas. Puede incluir también las preguntas de exámenes oficiales de los temas elegidos.
- **Marcadas:** las preguntas que marcas con la estrella durante un test.

**Cómo se generan los tests:**
- Los tests numerados se generan con semilla, así que siempre tienen las mismas preguntas y la nota es comparable entre intentos.
- "Repetir el test" mantiene las preguntas y baraja las opciones. "Nuevo aleatorio" saca otra combinación del banco.

## Estructura

```
data/temario.json          bloques, 58 temas, grupos, áreas transversales y tamaños de los tests
data/temas/<tema>.json     banco de preguntas de cada tema (la opción correcta va siempre la primera)
data/oficiales/<id>.json   exámenes oficiales con la respuesta de la plantilla y las anuladas
data/oficiales/temas.json  tema del temario de cada pregunta oficial (revisado a mano)
web/app.html               la app (pantallas, estilos y lógica)
tools/revisar.py           revisa los bancos (formato y sesgo de longitud de la correcta)
tools/build.py             une web/app.html con data/ y genera app/src/main/assets/index.html
tools/extraer_oficiales.py script usado para sacar las preguntas de los PDF de los exámenes
tools/clasificar_oficiales.py propone el tema de las preguntas oficiales nuevas (similitud con los bancos + orden del examen)
app/                       envoltorio Android (WebView) con firma fija
Code.gs                    script de Google para la copia en Drive
```

### Formato de una pregunta de tema

```json
{"q": "Enunciado…", "o": ["Correcta", "Incorrecta 1", "Incorrecta 2", "Incorrecta 3"], "e": "Explicación con la referencia (artículo, norma…)"}
```

La app baraja las opciones en cada intento. Los ids de las preguntas son el tema más su posición (`I.1:001`). Por eso, para no mezclar el historial, las preguntas nuevas se añaden siempre **al final** del archivo del tema.

## Sacar el APK

Cada vez que se sube un cambio a `main`, GitHub Actions hace lo siguiente:
1. Ejecuta `tools/build.py`.
2. Compila el APK.
3. Lo publica en **Releases** como `GSI-Tests.apk`.

Para instalarlo, ábrelo desde el móvil. Se instala encima de la versión anterior sin perder nada, porque la firma es siempre la misma (`app/gsitests.keystore`).

Antes de subir preguntas nuevas hay que pasar `python3 tools/revisar.py`, que comprueba el formato y el sesgo de longitud de las respuestas. La longitud nunca debe delatar la correcta: en cada tema la correcta debe ser la opción más larga en entre el 15 % y el 30 % de las preguntas (lo esperable al azar con 4 opciones es el 25 %), la más corta en como mucho el 35 %, y en ninguna pregunta puede ser claramente más larga que las demás.

En local: `python3 tools/build.py` y después Android Studio (Build → Build APK) o `gradle assembleRelease`.

## Copia en Google Drive

Pega `Code.gs` en un proyecto nuevo de script.google.com, despliégalo como aplicación web y pega la URL en la app (botón de la nube). Los pasos detallados también están en la app.

Es un script distinto del de OposTIC: guarda en la carpeta *Oposiciones GSI - copias*.

## Estado del banco

| Bloque | Temas con banco | Preguntas |
|---|---|---|
| I | I.1 – I.10 (completo) | 756 |
| II | II.1 – II.17 (completo) | 1198 |
| III | III.1 – III.15 (completo) | 934 |
| IV | IV.1 – IV.16 (completo) | 1028 |

Exámenes oficiales: 1.413 preguntas de 15 cuestionarios (2010–2025), todas clasificadas por tema. Los de 2010 y 2018 venían escaneados y se han pasado a texto con OCR y revisión manual.

Los 58 temas tienen banco (3916 preguntas en total: 60 por tema y 90 en los temas grandes). Los tests de bloque y los 20 simulacros ya están activos.
