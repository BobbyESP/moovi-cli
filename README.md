# Moovi CLI

Herramienta de línea de comandos para consultar **Moovi**, la plataforma Moodle de la Universidade de Vigo, en **modo de solo lectura** y a través de su API oficial de servicios web.

Permite listar tus cursos, ver el contenido de una asignatura, descargar sus archivos y carpetas, consultar el alumnado matriculado, revisar las tareas y leer los foros. No hace *scraping* y no modifica nada en Moovi.

> Documentación técnica: [`docs/architecture.md`](docs/architecture.md).

## Requisitos

- [uv](https://docs.astral.sh/uv/getting-started/installation/). Descarga el intérprete de Python 3.12 por su cuenta si no lo tienes; no hace falta instalar Python antes.
- Una cuenta de Moovi con contraseña propia. Si tu cuenta solo admite SSO, consulta la sección [Token manual](#token-manual-sso).

## Instalación

Desde la raíz del repositorio:

```bash
uv sync
```

Crea `.venv/` con Python 3.12 (fijado en `.python-version`), instala `moovi` en modo editable y las dependencias de desarrollo exactas que fija `uv.lock`.

Comprueba que funciona:

```bash
uv run moovi --version
uv run moovi --help
```

> **No hace falta activar nada.** `uv run` usa el `.venv` del proyecto y lo sincroniza si hace falta, así que sirve igual en una shell persistente que en una nueva (agentes, scripts, CI). Si prefieres tener `moovi` directamente en el `PATH`, activa `.venv` (`source .venv/bin/activate` o `.venv\Scripts\activate` en Windows) o instálalo como herramienta global con `uv tool install --editable .`.
>
> ¿Vienes del entorno conda anterior? Consulta [`docs/decisions/0001-migrar-a-uv.md`](docs/decisions/0001-migrar-a-uv.md); puedes borrarlo con `conda env remove -n moovi`.

## Configuración

Copia el fichero de ejemplo:

```bash
cp .env.example .env
```

La forma recomendada es dejar solo la URL y, opcionalmente, el usuario. **No hace falta guardar la contraseña**: `moovi login` la pide por terminal y guarda únicamente el token.

```dotenv
MOOVI_URL=https://moovi.uvigo.gal
# MOOVI_USER=tu_usuario
```

- Si defines `MOOVI_USER`, se usa como valor por defecto al preguntar.
- Si no lo defines, la CLI recuerda el usuario guardado con el token.
- `MOOVI_PASSWORD` solo es necesaria para `moovi login --no-input` en scripts o CI. No la guardes si vas a usar el login interactivo.

`.env` está en `.gitignore`: no se sube al repositorio. La contraseña nunca se pasa por argumentos de línea de comandos ni se guarda en disco.

`moovi` lee `.env` del directorio desde el que se ejecuta. Ejecútalo desde la raíz del repositorio o exporta las variables `MOOVI_*` en el entorno.

También puedes definir esas variables en el entorno; tienen prioridad sobre `.env`.

### Token manual (SSO)

Si el login por contraseña no funciona porque tu cuenta usa SSO:

1. Entra en Moovi con el navegador.
2. Abre <https://moovi.uvigo.gal/user/managetoken.php>.
3. Copia el token del servicio **Moodle mobile**.
4. Añádelo a `.env`:

```dotenv
MOOVI_TOKEN=el_token_copiado
```

Con `MOOVI_TOKEN` no hace falta `MOOVI_PASSWORD`.

## Uso rápido

```bash
uv run moovi login
uv run moovi courses
uv run moovi contents 12345
uv run moovi files 12345
uv run moovi download 12345 -o apuntes
uv run moovi participants 12345
uv run moovi assignments 12345
uv run moovi announcements 12345
uv run moovi forums 12345

# Para componer con herramientas Unix
uv run moovi courses --format raw | grep -i "matemáticas"
```

Cuando la salida va a un pipe o a un fichero, `moovi` escribe siempre en UTF-8, también en Windows.

## Comandos

### `moovi login`

Autentica contra Moovi, valida el token y lo guarda en `~/.cache/moovi/token.json` con permisos `0600` (ver [Seguridad](#seguridad-y-datos-personales)).

Si no hay una sesión válida, pide usuario y contraseña por terminal. La contraseña se introduce sin eco y no se guarda.

```bash
moovi login             # interactivo si no hay token válido
moovi login --force     # vuelve a pedir credenciales
moovi login --no-input  # usa MOOVI_USER/MOOVI_PASSWORD del entorno (scripts/CI)
```

Si ya hay un token válido, `moovi login` no pregunta nada. Usa `--force` para cambiar de cuenta o renovar la sesión.

### `moovi whoami`

Muestra tu identidad y la versión de Moodle.

```bash
moovi whoami
```

```
ID: 12345
USUARIO: usuario
NOMBRE: Nombre Apellido
SITIO: Moovi — 4.5 (Build: 20241007)
VERSIÓN: 4.5 (Build: 20241007)
FUNCIONES: 138
```

### `moovi courses`

Lista los cursos en los que estás matriculado.

```bash
moovi courses
moovi courses --limit 10
moovi courses --json
```

```
ID     SHORTNAME  NOMBRE                 VISIBLE
-----  ---------  ---------------------  -------
12345  M1         Matemáticas I          sí
12346  M2         Matemáticas II         no
```

### `moovi contents COURSE_ID`

Muestra las secciones y actividades de un curso.

```bash
moovi contents 12345
moovi contents 12345 --json
```

```
ID  SECCIÓN  RESUMEN       MÓDULOS
--  -------  ------------  ------------------------
1   Tema 1   Introducción  [forum] Foro de avisos
                           [resource] Apuntes (oculta)
```

En JSON, cada sección mantiene sus módulos como objetos (con sus `files`), y el resumen incluye `summary` (HTML) y `summary_text` (texto).

### `moovi files COURSE_ID [MODULE_ID ...]`

Lista los archivos descargables de los módulos de tipo recurso y carpeta, con la ruta local que usará `download`.

```bash
moovi files 12345
moovi files 12345 678 679   # solo esos módulos
moovi files 12345 --json
```

```
MÓDULO  RUTA                            TAMAÑO   MODIFICADO
------  ------------------------------  -------  --------------------
678     Tema 1/Apuntes.pdf              1.2 MB   2026-02-01 10:30 UTC
679     Tema 1/Prácticas/p1/enunciado.pdf  88.4 KB  2026-02-03 09:00 UTC
```

### `moovi download COURSE_ID [MODULE_ID ...]`

Descarga todo el curso o solo los módulos indicados. Una carpeta de Moovi se descarga completa y conserva sus subcarpetas.

```bash
moovi download 12345                  # en ./moovi-12345
moovi download 12345 -o apuntes       # en ./apuntes
moovi download 12345 678 679 -o apuntes
moovi download 12345 -o apuntes --overwrite
```

Se puede repetir para sincronizar:

| Estado | JSON/CSV | Significado |
|---|---|---|
| descargado | `downloaded` | Se ha guardado el archivo. |
| al día | `skipped` | El archivo local coincide en tamaño y fecha. |
| conflicto | `conflict` | El archivo local es distinto. **No se toca** salvo con `--overwrite`. |
| error | `failed` | No se pudo descargar; el resto continúa. |

Si algún archivo termina en `conflict` o `failed`, el comando sale con código `1`. Las descargas son atómicas: un corte nunca deja un archivo a medias ni estropea el anterior.

Desde código, la misma operación se compone en dos pasos:

```python
from moovi.infra.file_store import LocalFileStore

files = services.files.list_files(12345, module_ids=[678])
results = services.files.download(files, into=LocalFileStore("apuntes"))

# O con progreso, resultado a resultado:
for result in services.files.iter_download(files, LocalFileStore("apuntes")):
    print(result.status, result.file.path)
```

### `moovi participants COURSE_ID`

Lista las personas matriculadas y sus roles. Muestra el `id` interno de Moodle y el `id_number` («ID number») que Moovi usa para el identificador de UVigo. **Por defecto omite el correo electrónico.**

```bash
moovi participants 12345
moovi participants 12345 --emails
moovi participants 12345 --json
```

```
ID   ID NUMBER  NOMBRE    APELLIDOS    GRUPOS                                      ROLES        ÚLTIMO ACCESO
---  ---------  --------  -----------  ------------------------------------------  -----------  -------------------
7    297275     Ana       Alumna       PROII_1 (Laboratorio); MODALIDAD_GLOBAL     Alumno/a     2023-11-14 22:13 UTC
8    123456     Profesor  Uno          PROII_A (Teoría)                            Profesor/a   2023-11-14 22:13 UTC
```

`id` es el identificador interno de Moodle; `id_number` es el campo «ID number» de la ficha de usuario, que en Moovi contiene el identificador de UVigo. Son valores distintos y pueden no coincidir.

Los grupos son los que el profesorado crea en *Participantes > Grupos*. Una persona puede estar en varios.

En JSON, los nombres van separados, `full_name` se calcula y los grupos son una lista de objetos:

```json
{
  "id": 7,
  "id_number": "297275",
  "first_name": "Ana",
  "last_name": "Alumna",
  "full_name": "Ana Alumna",
  "groups": [{"id": 146, "name": "PROII_1 (Laboratorio)"}],
  "roles": [{"id": 5, "short_name": "student", "name": ""}]
}
```

La CLI usa `name` del rol si viene informado y, si no, traduce `short_name` para la tabla. Moovi deja `name` vacío en roles como `student` o `editingteacher`.

### `moovi assignments COURSE_ID`

Lista las tareas del curso con sus fechas.

```bash
moovi assignments 12345
moovi assignments 12345 --json
```

```
ID   NOMBRE       ENTREGA              CIERRE  NOTA MÁX.
---  -----------  -------------------  ------  ----------
501  Práctica 1   2024-01-01 00:00 UTC  —       100
```

## Leer los foros

Se navega en tres pasos, usando en cada uno el `ID` que muestra el anterior:

```bash
moovi forums 12345          # foros del curso
moovi discussions 2218      # hilos de un foro (FORUM_ID)
moovi posts 48026           # mensajes de un hilo (DISCUSSION_ID)
```

### `moovi forums COURSE_ID`

```
ID    NOMBRE         TIPO     HILOS
----  -------------  -------  -----
2217  Foro de novas  news     4
2218  Foro xeral     general  12
```

### `moovi discussions FORUM_ID`

Muestra los 10 hilos con actividad más reciente; cambia el número con `--limit`. Los hilos fijados pueden aparecer primero.

```
ID     ASUNTO                 AUTOR        ÚLTIMA ACTIVIDAD      RESPUESTAS
-----  ---------------------  -----------  --------------------  ----------
48026  Duda sobre la entrega  Ana Alumna   2026-03-02 17:40 UTC  2
```

### `moovi posts DISCUSSION_ID`

Muestra el hilo completo. Cada respuesta aparece detrás del mensaje que contesta, con sangría según su profundidad. `--limit N` se queda con los N primeros mensajes en ese orden.

```
ID     AUTOR             FECHA                 MENSAJE
-----  ----------------  --------------------  ----------------------------------
63251  Ana Alumna        2026-03-02 10:00 UTC  Duda sobre la entrega
                                               ¿Se puede entregar en parejas?
                                               Adjuntos: borrador.pdf
63260  ↳ Profesor Uno    2026-03-02 12:15 UTC  Sí, indicad los dos nombres.
63262    ↳ Ana Alumna    2026-03-02 17:40 UTC  Gracias.
```

En la tabla y el CSV, los enlaces muestran su URL y las imágenes aparecen como `[imagen: descripción]`.

En JSON cada mensaje incluye `parent_id` (`null` en el inicial), `message` (HTML original), `message_text`, `attachments`, `deleted` y `private_reply`. Los adjuntos se listan con su nombre y URL; `download` no los descarga.

Ves lo mismo que verías en la web: Moovi aplica tus permisos, los mensajes eliminados u ocultos llegan con un texto genérico y en los foros de pregunta y respuesta puede que no veas otras respuestas hasta publicar la tuya. Leer un hilo no publica ni modifica nada.

## Manejo del foro de noticias de Moovi

Moovi crea automáticamente en cada materia un foro de noticias al que se suscriben obligatoriamente todos los participantes. Se usa para enviar avisos al alumnado.

`moovi announcements` localiza ese foro por su tipo (`news`), no por su nombre, porque el nombre cambia con el idioma o puede renombrarse. Es un atajo para el foro de noticias; para los demás foros usa [`forums`, `discussions` y `posts`](#leer-los-foros). Para ver las respuestas a un anuncio, pasa a `posts` el número de la columna `HILO`.

```bash
moovi announcements 12345
moovi announcements 12345 --limit 20
moovi announcements 12345 --json
moovi announcements 12345 --format raw
```

Sin `--limit`, muestra los 10 anuncios más recientes. Si una materia no tiene foro de noticias, el comando lo indica y lista los foros disponibles para usar con `--forum-id`.

```
ID     FECHA                 AUTOR                 ASUNTO                                   RESPUESTAS  HILO
-----  --------------------  --------------------  ---------------------------------------  ----------  -----
63251  2026-07-13 08:51 UTC  Daniel González Peña  PROII: Notas finales de la convocatoria  0           48026
```

En Moovi el foro suele llamarse `Foro de novas` o `Foro de anuncios`, pero el nombre no es fiable. El identificador estable es `type = "news"` y, como refuerzo, `forcesubscribe = 1`.

Si hay varios foros de noticias y no se puede elegir uno solo, el comando muestra los candidatos y pide elegir con `--forum-id`:

```bash
moovi announcements 12345 --forum-id 2217
```

También puedes usar `--forum-id` si la materia no tiene un foro `news` y quieres consultar otro foro concreto.

### `moovi announcement-content ANNOUNCEMENT_ID`

Muestra el contenido de un anuncio. El id es el que aparece en la columna `ID` de `moovi announcements` (no el de la columna `HILO`).

```bash
moovi announcement-content 63251
moovi announcement-content 63251 --json
moovi announcement-content 63251 --format raw
```

```
ID: 63251
DISCUSIÓN: 48026
ASUNTO: PROII: Notas finales de la convocatoria de julio
AUTOR: Daniel González Peña
FECHA: 2026-07-13 08:51 UTC
MODIFICADO: 2026-07-13 08:51 UTC
MENSAJE: Se han publicado en Moovi las notas...
  La revisión será...
```

En JSON se incluyen las dos versiones del mensaje:

- `message`: HTML original de Moodle.
- `message_text`: texto limpio, con párrafos.

En `--format raw` se usa `message_text` aplanado a una línea para no romper el CSV.

## Opciones comunes

| Opción | Descripción |
|---|---|
| `--format table` | Salida legible para humanos. Es el formato por defecto. |
| `--format json` | JSON por `stdout`, pensado para agentes y scripts. |
| `--format raw` | CSV plano, pensado para componer con `grep`, `sort`, `cut` o `awk`. |
| `--json` | Alias de `--format json`. |
| `--limit N` | Limita el número de elementos de los listados. |

Con `--format json`, la estructura usa los nombres del dominio (`short_name`, `full_name`, `due_date`...). **El HTML de Moodle se conserva tal cual**; la tabla y el CSV lo convierten a texto. Cuando un campo HTML necesita una versión legible en JSON, se añade como `<campo>_text` sin sustituir al original (`summary_text`, `message_text`).

## Filosofía: la CLI no filtra, tú compones

`moovi` no incluye `--role`, `--search` ni `--sort`. Todo eso se resuelve con `grep`, `sort`, `cut` o `jq` sobre `--format raw` o `--format json`. Así la CLI se mantiene pequeña y predecible.

```bash
# Buscar un curso por nombre
moovi courses --format raw | grep -i "matemáticas"

# Alumnado de un curso (la columna roles usa los shortname de Moodle)
moovi participants 1686 --format raw | grep ',student'

# Profesorado
moovi participants 1686 --format raw | grep -E ',(editingteacher|teacher)'

# Alumnado de un grupo concreto
moovi participants 1686 --format raw | grep ',PROII_1 (Laboratorio),'

# Alumnado ordenado por apellidos
moovi participants 1686 --format raw | tail -n +2 | sort -t, -k4

# Tareas ordenadas por fecha de entrega
moovi assignments 1686 --format raw | tail -n +2 | sort -t, -k4

# Quedarse solo con el shortname de los cursos
moovi courses --format raw | tail -n +2 | cut -d, -f2

# Filtro estructurado con jq
moovi participants 1686 --json \
  | jq -r '.[] | select(any(.roles[]; .short_name == "student")) | [.id, .full_name] | @tsv'
```

`--format raw` genera CSV con cabecera, fechas ISO-8601, booleanos `true`/`false` y los roles separados por `;`. Las comas dentro de un campo se entrecomillan; para consultas complejas sobre nombres con comas, `--format json` + `jq` es más robusto que `cut`.

Columnas de `--format raw`:

| Comando | Columnas |
|---|---|
| `whoami` / `login` | `user_id, username, full_name, site_name, release, functions_count` |
| `courses` | `id, short_name, full_name, visible, start_date` |
| `contents` | `section_id, section_name, summary_text, modules` |
| `files` | `module_id, path, size, modified, mime_type, url` |
| `download` | `status, module_id, path, size, error` |
| `participants` | `id, id_number, first_name, last_name, groups, roles, last_access, email` |
| `assignments` | `id, course_id, name, due_date, cutoff_date, max_grade` |
| `announcements` | `id, created, author, subject, num_replies, pinned, locked, discussion_id` |
| `announcement-content` | `id, discussion_id, subject, author, created, modified, message_text` |
| `forums` | `id, name, type, num_discussions, force_subscribe` |
| `discussions` | `id, post_id, subject, author, created, modified, num_replies, pinned, locked` |
| `posts` | `id, parent_id, discussion_id, author, created, modified, subject, message_text, attachments, deleted, private_reply` |

En `contents`, se genera una fila por sección y la columna `modules` une los módulos con `;` en formato `mod_name:nombre:1|0`. En `participants`, la columna `email` existe siempre y queda vacía salvo que uses `--emails`; `id_number` también existe siempre y queda vacía si Moovi no la informa.

La columna `groups` une los grupos con `;`. Si un nombre de grupo contuviera `;`, se sustituye por `#` para que no rompa el campo. Las comas, comillas y saltos de línea se entrecomillan según el estándar CSV.

## Códigos de salida

| Código | Significado |
|---|---|
| `0` | Correcto. |
| `1` | Descarga parcial: algún archivo quedó en `conflict` o `failed`. |
| `2` | Error de configuración o autenticación (`.env`, credenciales, token), o un argumento o id que no sirve. |
| `3` | Error de la API o de red. |
| `4` | Moovi ha denegado el acceso (permisos insuficientes). |

Con `--format json` (o `--json`), los errores se escriben en `stderr` como:

```json
{"error": {"type": "AuthorizationError", "code": null, "message": "..."}}
```

## Problemas frecuentes

**`moovi: command not found`**

`moovi` solo está en el `PATH` con `.venv` activado. Sin activarlo, ejecútalo desde la raíz del repositorio con:

```bash
uv run moovi courses --json
```

Si sigue fallando, recrea el entorno con `uv sync --reinstall`.

**`Credenciales incorrectas`**

Revisa el usuario y la contraseña que introduces en `moovi login`. Si tu cuenta solo usa SSO, configura `MOOVI_TOKEN` como se explica arriba.

**`No hay sesión válida. Ejecuta moovi login`**

No hay token cacheado y la CLI no tiene credenciales para renovarlo:

```bash
uv run moovi login
```

**`El token de Moovi no es válido o ha caducado`**

Fuerza un login nuevo:

```bash
uv run moovi login --force
```

Si no tienes contraseña, renueva `MOOVI_TOKEN`.

**`Moovi ha denegado el acceso`**

La cuenta no tiene permisos para esa función en ese curso (por ejemplo, no eres profesor del curso). Comprueba el rol en Moovi.

**Error de red o HTTP 5xx**

Moovi no responde o está en mantenimiento. La CLI reintenta una vez los errores 5xx; si persiste, espera y vuelve a intentarlo.

## Seguridad y datos personales

- El token se guarda en `~/.cache/moovi/token.json` con permisos `0600`; la contraseña no se guarda. Windows no aplica esos permisos: el fichero hereda los de su carpeta, que en el perfil de usuario solo dan acceso a tu cuenta, a SYSTEM y a los administradores. Si cambias `XDG_CACHE_HOME`, elige una carpeta privada.
- `moovi login` pide la contraseña por terminal con `getpass`, sin eco y sin dejarla en el historial.
- Un agente no debe pedirte la contraseña por chat: si no hay sesión, debe indicarte que ejecutes `moovi login`.
- El cliente limita las funciones a una lista de solo lectura.
- Al descargar, el token solo se envía a la URL de Moovi configurada y nunca en la URL. Los nombres remotos se sanean para que no puedan escribir fuera del destino.
- `participants` oculta los correos salvo que uses `--emails`; el `id_number` de UVigo se muestra por defecto porque es el identificador que usa Moovi en su interfaz de participantes.
- Los datos de alumnado que consultes pueden acabar en el contexto de un agente o en los registros de tu terminal. Pide solo lo necesario y no vuelques listados completos sin motivo.

## Desarrollo

```bash
uv run pytest            # unitarios, integración y e2e con Moodle falso
uv run pytest -m live    # contra Moovi real (requiere .env y MOOVI_E2E=1)
```

Gestión de dependencias:

```bash
uv add <paquete>          # dependencia en runtime (hoy no hay ninguna: ver docs/architecture.md)
uv add --dev <paquete>    # dependencia de desarrollo
uv lock --upgrade         # actualizar versiones dentro de los rangos de pyproject.toml
uv sync --locked          # instalar exactamente lo de uv.lock y fallar si está desfasado
```

`uv.lock` se versiona: garantiza que todos los entornos usan las mismas versiones.

Antes de tocar código, lee [`docs/architecture.md`](docs/architecture.md) y [`AGENTS.md`](AGENTS.md).
