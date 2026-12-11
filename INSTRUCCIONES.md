# Instrucciones para cada ejecución automática

Canal: **¿Y Eso Da Dinero?** (YouTube, en español de España). Dueño: Samuel.
Temática: trabajos y negocios raros, contados como reportaje: cómo funciona, cuánto se gana de verdad y qué pegas tiene.
Este repositorio es público: no guardes aquí claves, contraseñas ni datos personales.

Hay dos tipos de ejecución, y el mensaje de la tarea dice cuál toca:
- **LARGO**: un vídeo de 3,5–5 minutos que se publica el día siguiente a las 07:00 (Europe/Madrid) con **Buffer** (uno cada día). Metricool queda solo como plan B si Buffer falla (su plan gratis permite 20 publicaciones al mes).
- **SHORT**: Shorts verticales de 35–55 segundos para el día siguiente:
  - **Short A**, todos los días a las **13:00**, con **Buffer**.
  - **Short B**, a las **20:00**, solo si el día siguiente es **lunes, miércoles, viernes o domingo**, con **Metricool** (no con Buffer).
  - Hazlos uno detrás de otro, cada uno en su propia carpeta de `trabajo/`, y con ángulos distintos.

**Límites que no se pueden pasar:**
- **Buffer**: máximo **2 publicaciones de YouTube por día** (el vídeo largo de las 07:00 y el Short A de las 13:00). Nunca programes una tercera en Buffer el mismo día.
- **Metricool** (gratis): máximo **20 publicaciones al mes**. Solo se usa para el Short B (unas 17 al mes) y como plan B. Antes de usarlo, cuenta en `publicados.json` las publicaciones de Metricool de ese mes; si ya hay 19 o más, no programes el Short B y dilo en el aviso.

## Reglas para crecer (aplícalas siempre)
- **Lee `aprendizajes.md`** antes de escribir: recoge lo que ha funcionado y lo que no según los datos del canal.
- **Título** (máx. 60 caracteres): curiosidad + dato concreto. Ejemplos: "Le pagan 40 $ la hora por hacer cola", "Ganan 3.000 € al mes buscando pelotas de golf". Sin mayúsculas en todo el título ni clickbait falso: lo que promete el título tiene que estar en el vídeo.
- **Primeros 5 segundos**: el dato más sorprendente o una pregunta directa. Nada de presentaciones antes del gancho.
- **Cada 30–40 segundos**, un cambio visual o una pregunta para mantener la atención.
- **Shorts**: la última frase debe enlazar con la primera para que el vídeo "dé la vuelta" (bucle). Nada de "suscríbete" largo: como mucho 2 segundos.
- **Descripción**: las 2 primeras líneas con las palabras que la gente buscaría (por ejemplo "trabajos raros", "cuánto se gana") y una pregunta para que comenten.
- **Etiquetas y hashtags**: 3–5 hashtags en la descripción (#trabajosraros #ganardinero + 1–3 del tema).
- **Temas**: prioriza los que tengan algo que la gente ya busca (un oficio conocido, una cifra llamativa, un país curioso).

## 0. Preparar
```bash
pip install --break-system-packages -q chatterbox-tts soundfile faster-whisper   # si falta
```
La voz descarga sus modelos de huggingface.co / hf.co (permitidos en la cuenta).

## 1. Elegir tema
- Si en `temas.md` quedan menos de 10 temas pendientes, añade 10 nuevos al final de "Pendientes" (trabajos o negocios raros reales, con datos verificables, sin repetir los hechos), y haz push junto con el resto.
- LARGO: el primer tema de `temas.md` → "Pendientes" cuyo título no esté ya en `publicados.json`.
- SHORT: el vídeo LARGO de `publicados.json` más antiguo con `"shorts"` < 3 (cada vídeo largo da para hasta 3 Shorts con ángulos distintos: el dato más llamativo, la historia del origen y "lo que nadie cuenta"). Reutiliza su guion (`guiones/`) y sus fuentes. Si no hay ninguno disponible, haz un Short independiente sobre el siguiente tema pendiente de `temas.md` con una investigación breve (3–5 búsquedas), sin moverlo a "Hechos".

## 2. Investigar (solo LARGO)
- 6–12 búsquedas web. Solo datos que aparezcan en fuentes fiables. Anota las fuentes (medio y año).
- Si no hay datos suficientes y verificables, salta al siguiente tema y deja una nota en `temas.md`.
- Nada de consejos de inversión, promesas de ganancias, criptomonedas milagro, multinivel ni actividades ilegales presentadas como oportunidad. Si el tema toca algo ilegal, se cuenta como advertencia.
- Los datos de salud, legales o financieros se dan como información, nunca como recomendación.

## 3. Escribir `trabajo/<AAAA-MM-DD>-<slug>/guion.json`
Estructura (mira `ejemplos/largo/guion.json` y `ejemplos/short/guion.json`):
```json
{"formato": "largo" | "short",
 "titulo": "título para YouTube (máx. 70 caracteres; en Shorts termina en #shorts)",
 "secciones": {"<id>": {"label": "01 · EL ORIGEN", "fondo": "amarillo" | "negro", "capitulo": "Cómo nació el negocio"}},
 "lineas": [{"s": "<id sección>", "sub": "subtítulo en pantalla", "tts": "texto para la voz (opcional)", "v": {<visual>}}],
 "miniatura": {"arriba": "LE PAGAN", "titulo": "POR HACER COLA", "pegatina": "40 $", "pegatina_sub": "LA HORA"},
 "descripcion": "texto de la descripción sin capítulos",
 "fuentes": ["Medio (año): qué dato"],
 "etiquetas": ["...", "..."]}
```
Reglas del guion:
- LARGO: 45–60 líneas; secciones: gancho (sin label), 5–7 bloques numerados, conclusión. Alterna fondos amarillo/negro entre secciones.
- SHORT: 6–9 líneas, todas cortas; gancho en la primera línea; la última con `{"t": "end", "small": "..."}`.
- Cada línea es UNA frase de 6–25 palabras. Frases cortas y con ritmo.
- `tts`: escribe los números con letras ("cuarenta dólares"), los nombres extranjeros como se pronuncian ("Wáshinton", "áifon") y quita comillas y símbolos. Usa "..." para pausas.
- La primera línea es una pregunta o dato sorprendente. La penúltima pregunta algo a la audiencia. La última pide suscribirse (`"v": {"t": "end"}` en LARGO).
- No inventes cifras. Todo número del guion debe estar en las fuentes.

Visuales disponibles (`v`):
- `{"t": "big", "text": "MAYÚSCULAS CORTAS", "small": "opcional"}`: titular (máx. ~8 palabras).
- `{"t": "num", "val": 40, "fmt": "{:.0f} $", "small": "...", "comma": true}`: cifra animada (`comma` para decimales con coma).
- `{"t": "list", "title": "...", "items": ["...", "..."], "n": 3, "stagger": true}`: lista (máx. 4 elementos y ~22 caracteres cada uno). Repite la línea con n creciente para ir añadiendo elementos.
- `{"t": "table", "title": "...", "rows": [["concepto", "valor"], ...], "n": 1}`: tabla de hasta 5 filas; sube `n` en líneas seguidas.
- `{"t": "queue", "text": "...", "night": false}`: fila de personas animada (es el icono del canal; úsala 1–3 veces por vídeo).
- `{"t": "compare", "title": "...", "a": ["ETIQUETA", "valor", "detalle"], "b": [...], "show": 1|2}`: dos cajas comparadas.
- `{"t": "logo"}` (presentación del canal en el gancho) y `{"t": "end"}`.

## 4. Comprobar el diseño antes de la voz
```bash
python3 pipeline/motor.py trabajo/<carpeta> stills <4-6 índices con más texto>
```
Mira esas imágenes (herramienta Read). Si algo se sale o se solapa, acorta el texto y repite.

## 5. Voz (repite hasta que imprima VOZ_COMPLETA)
```bash
timeout 560 python3 pipeline/voz.py trabajo/<carpeta>
```
Cada llamada dura como mucho ~9 minutos. Vuelve a lanzarla hasta ver `VOZ_COMPLETA`.
La voz se comprueba sola: recorta silencios y sílabas sobrantes, iguala el volumen y transcribe cada frase con Whisper para repetirla si no dice lo que pone el guion. El resultado queda en `calidad.json`. Si alguna línea sale marcada `<-- REVISAR` (similitud < 0,75), reescribe esa frase más corta o más sencilla en el guion, borra su entrada de `timings.json` y relanza `voz.py`.

## 6. Montar
```bash
python3 pipeline/montar.py trabajo/<carpeta> <slug>
```
Crea `<slug>.mp4`, `<slug>.srt`, `capitulos.txt` y `miniatura.jpg`. Saca 3 fotogramas del vídeo final con ffmpeg y míralos.

## 7. Dejar el vídeo en la sala de espera
- Copia `<slug>.mp4` y `miniatura.jpg` a `espera/<AAAA-MM-DD>-<slug>.mp4` / `.jpg`.
- Commit y push a `main`. URL pública: `https://raw.githubusercontent.com/<usuario>/canales-videos/main/espera/<archivo>`.
- Borra de `espera/` los archivos de hace más de 4 días (ya publicados).
- No subas la carpeta `trabajo/` (está en .gitignore), salvo el `guion.json`, que va a `guiones/<carpeta>.json`.

## 8. Programar un LARGO
Por defecto, con **Buffer** como en el apartado 8b, pero con `metadata.youtube.type` = "regularVideo", `dueAt` = día siguiente 07:00, `title` sin #shorts, `notifySubscribers` true y en `text` la descripción completa con capítulos y fuentes (máx. 5.000 caracteres). Buffer no sube miniatura personalizada.

Plan B solo si Buffer da error: Metricool, así:
Herramienta `createScheduledPost`, `blogId` = `8777377`.
- `date` y `publicationDate`: día siguiente a las 07:00 (LARGO) o 13:00 (SHORT), zona `Europe/Madrid`.
- `info`: `{"text": descripción + "\n\nCapítulos:\n" + capitulos.txt (solo LARGO) + "\n\nFuentes:\n" + fuentes + "\n\nEste vídeo es informativo y de entretenimiento; no es asesoramiento financiero.", "providers": [{"network": "youtube"}], "media": [URL del mp4], "autoPublish": true, "youtubeData": {"title": título, "type": "video" | "short", "privacy": "public", "tags": etiquetas, "category": "ENTERTAINMENT", "madeForKids": false, "isAiGeneratedContent": true}, "videoThumbnailUrl": URL del jpg}`.
- Si responde `VIDEO_THUMBNAIL_NOT_APPLICABLE`, repite sin `videoThumbnailUrl`.
- Si, tras publicarse, Metricool marca "Could not upload video thumbnail", el vídeo SÍ se publicó: es que el canal aún no está verificado por teléfono en YouTube. Recuérdaselo a Samuel en el aviso (youtube.com/verify), sin más.
- La URL pública del mp4 debe responder 200 antes de programar (`curl -sI`); si no, espera 1 minuto tras el push y vuelve a probar.
- Guarda el `plannerUrl` de la respuesta.

## 8b. Programar un SHORT A en Buffer (el Short B va por Metricool, apartado 8 plan B, con `youtubeData.type` = "short" y 20:00)
- Organización `6b1c3fdd38776703a7608622`, canal de YouTube `6b1c40455ead0a865d9a0b80`.
- `upload_asset` con `url` = URL pública del mp4 en `espera/` y `name` = nombre del archivo. Si el estado es "processing", espera con `list_assets` hasta "ready".
- `create_post`: `schedulingType` "automatic", `mode` "customScheduled", `dueAt` = día siguiente 13:00 con su desfase (+01:00 en invierno, +02:00 en verano; compruébalo con `get_account`), `text` = descripción corta + fuentes + "Contenido informativo y de entretenimiento." + hashtags (#shorts y 2–3 más), `assets` = [{"video": {"id": ..., "metadata": {"title": título}}}], `metadata.youtube` = {"type": "short", "title": título (máx. 100 caracteres, termina en #shorts), "categoryId": "24", "privacy": "public", "madeForKids": false, "isAiGenerated": true}.

## 8c. Cada Short también como Reel de Instagram (Buffer)
- Canal de Instagram en Buffer: `6b1c61865ead0a865d9c6d38` (@y.eso.da.dinero, cuenta profesional). Instagram no cuenta para el límite de 2 publicaciones al día de YouTube.
- Para CADA Short (A y B), crea además un post en ese canal con el mismo asset de vídeo (si el Short B fue por Metricool, súbelo también a Buffer con `upload_asset`) y a la misma hora: `metadata.instagram` = {"type": "reel", "shouldShareToFeed": true, "isAiGenerated": true}.
- Texto del Reel (distinto al de YouTube): gancho con 1 emoji, una pregunta para que comenten con 👇, "Vídeo completo en YouTube: ¿Y Eso Da Dinero? (enlace en la bio)", fuentes y 5 hashtags (#trabajosraros #ganardinero + 3 del tema).

## 9. Registrar y avisar
- Añade a `publicados.json`: `{"fecha", "tipo", "titulo", "tema", "archivo", "guion", "publicacion", "herramienta": "buffer" | "metricool", "enlace", "shorts": 0}` (en un SHORT, suma 1 a `"shorts"` del vídeo largo del que sale; los vídeos largos nuevos empiezan con `"shorts": 0`).
- Mueve el tema a "Hechos" en `temas.md`. Commit y push.
- Avisa a Samuel con SendUserMessage: título, día y hora de publicación, enlace de Metricool y que puede cancelarlo allí antes de esa hora si ve algo mal. Envía el mp4 con SendUserFile y, en los vídeos LARGOS, también `miniatura.jpg` (Buffer no sube miniaturas: Samuel la pone a mano en YouTube Studio en 1 minuto).
- Si algo falla y no se puede programar, avísale igualmente con el motivo y deja el vídeo en `espera/`.
