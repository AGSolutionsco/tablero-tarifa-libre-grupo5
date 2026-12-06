# Tablero de inteligencia de negocios — Tarifa Libre (Grupo 5)

Universidad Autónoma del Caribe · Facultad de Ingeniería  
Asignatura: Inteligencia de Negocios · Docente: José Antonio Crespo Epiayú (`jacrespoe`)  
Cliente: **Tarifa Libre** (cliente 3, movilidad)  
**Repositorio:** https://github.com/AGSolutionsco/tablero-tarifa-libre-grupo5

## Qué es

Tablero web para el gerente de operaciones de la ciudad: ver dónde falta oferta de conductores y si la tarifa sugerida se aleja de la acordada. Incluye carga con reglas, seis indicadores con semáforo, filtros, detalle con clic, inicio de sesión (administrador / consulta) y pantalla de carga solo para administradores.

Pregunta de negocio: ¿en qué zonas y horarios dar incentivos para que haya conductores, y cómo ajustar la tarifa sugerida?

## Integrantes

| Rol | Nombre | Código | Correo | GitHub |
| --- | --- | --- | --- | --- |
| Líder y analista | Carlos Alberto Galviz Seni | 102110097 | Carlos.galviz@uac.edu.co | Carlosgalvizs |
| Ingeniero de datos | Jesús Viloria | 92310281 | jesus.viloria1@uac.edu.co | jesusv76 |
| Desarrollador de la lógica | José Carlos Vargas | 91520928 | jose.vargas47@uac.edu.co | jkarvar |
| Desarrollador de pantallas | Armando Guerra | 92310227 | armando.guerra1@uac.edu.co | AGSolutionsco |
| Calidad y despliegue | Adela García Pautt | 102320006 | Adela.garcia@uac.edu.co | PENDIENTE |

## Cómo instalar y ejecutar (local)

1. Python 3.11+ y PostgreSQL con el esquema de `esquema.sql` ya aplicado.
2. Clonar el repositorio y crear el entorno:

```powershell
cd tablero-tarifa-libre-grupo5
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

3. Copiar `.env.ejemplo` a `.env` y completar `DB_*` y `FLASK_SECRET_KEY` (nunca subir `.env`).
4. Crear el primer administrador (si aún no existe):

```powershell
py crear_admin.py
```

5. Crear o actualizar el usuario del docente (Momento 4):

```powershell
py crear_docente.py
```

6. Arrancar el tablero:

```powershell
py app_carga.py
```

Abre `http://127.0.0.1:8050`. La primera pantalla es el inicio de sesión.

## Pruebas automáticas

```powershell
py -m pytest -q
```

Al cierre del Momento 4: **100 pruebas pasando** (ver `docs/evidencia_pytest_momento4.txt`). Incluyen reglas de carga, cuadre leídas = cargadas + rechazadas, `id_viaje` calificado con año, indicadores con datos hechos a mano y redirección al login sin sesión.

## Archivo de cierre (Momento 4)

- Grupo 5 → `Cliente3_solicitudes_viaje_noviembre.xlsx`
- Cargarlo por la pantalla de **Carga** (perfil administrador), sin editar el Excel.
- El periodo de carga admite hasta el **30/11/2026** (`reglas.PERIODO_HASTA`) para que noviembre entre sin intervención manual.
- El cierre reutiliza `id_viaje` de 2025: la carga los guarda como `V…-2026` (ajuste registrado) para no perder el mes nuevo.
- Carga local verificada: **6740 leídas · 6636 cargadas · 104 rechazadas**; noviembre 2026 aparece en el filtro (6636 solicitudes).

## Publicación

El Momento 3 dejó el tablero en local. En el Momento 4 debe quedar **publicado en internet** con HTTPS, login obligatorio y usuario `docente` administrador. Anoten aquí la URL cuando esté desplegada:

- Dirección pública: `[PENDIENTE — completar al publicar]`
- Base de datos: PostgreSQL del grupo / servidor del curso
- Usuario docente: `docente@uac.edu.co` (contraseña solo en EXIA «Texto en línea»)

## Documentación

- `docs/decisiones.md` — decisiones y opciones descartadas
- `documentos/` — entregas de Momentos 1–3 (y 4 al cerrar)
- `analisis/` — inspección de archivos del cliente

## Seguridad

- Contraseñas con **bcrypt** en la tabla `usuario`.
- Sin contraseñas en el código ni en este README.
- Perfil **consulta** no ve la pantalla de carga ni la de usuarios.
- Botón **Cerrar sesión** en el tablero.

## Estado

Momentos 1–3 en el repositorio. Momento 4 terminado: 100 pytest OK, noviembre cargado en el tablero, `docs/decisiones.md` y documento Word M4 armados; falta publicar la URL pública, repetir la carga por la UI allá y registrar la validación con el cliente asignado.

## Despliegue

Dirección pública del tablero: https://tablero-tarifa-libre-grupo5.onrender.com/

El tablero está publicado en Render como servicio web (plan gratuito) y se
conecta a una base PostgreSQL alojada también en Render.

### Cómo se publica
1. El servicio lee el código de la rama `main` de este repositorio.
2. Build: `pip install -r requirements.txt`
3. Arranque: `gunicorn app_carga:server --bind 0.0.0.0:$PORT --timeout 180`
4. Variables de entorno del servicio (no están en el repositorio):
   `DATABASE_URL`, `FLASK_SECRET_KEY` y `SESSION_COOKIE_SECURE=true`.

### Preparar la base de datos publicada
1. Crear las tablas con `esquema.sql`.
2. Cargar los archivos del cliente con `python carga.py`, apuntando a la base
   publicada mediante la variable `DATABASE_URL`.
3. Crear los usuarios con `python crear_admin.py` y `python crear_docente.py`.

### Acceso
Todas las pantallas exigen iniciar sesión. Los perfiles son administrador
(carga datos y gestiona usuarios) y consulta (solo mira). Las contraseñas no
están en el repositorio.

### Nota
El servicio gratuito se duerme tras 15 minutos sin visitas; la primera visita
puede tardar cerca de un minuto. La base gratuita de Render expira 30 días
después de crearse.
