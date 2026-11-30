"""Interfaz web local, deliberadamente sencilla, para el avance 3."""

from datetime import date
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape
from mimetypes import guess_type
from pathlib import Path
import re
import secrets
from urllib.parse import parse_qs, urlencode, urlparse

from .accion_moderacion import AccionModeracion
from .categoria import Categoria
from .curso import Curso
from .filtro_busqueda import FiltroBusqueda
from .periodo_academico import PeriodoAcademico
from .perfil import Perfil
from .recurso import Recurso
from .repositorio import RepositorioAcademico
from .tipo_recurso import TipoRecurso
from .usuario import Administrador, Estudiante


class AplicacionWeb:
    """Servicio de aplicación que conecta la web con el modelo POO."""

    def __init__(self, repositorio=None, directorio_subidas=None):
        self.repositorio = repositorio or RepositorioAcademico("Repositorio Web Académico UNSCH")
        self.sesiones = {}
        self.directorio_subidas = Path(directorio_subidas or "uploads")

    def preparar_datos_iniciales(self):
        if not self.repositorio.buscar_curso("IS-282"):
            self.repositorio.registrar_curso(Curso("IS-282", "Programación Orientada a Objetos"))
        if not self.repositorio.buscar_curso("IS-281"):
            self.repositorio.registrar_curso(Curso("IS-281", "Estructura de Datos"))
        if not self.repositorio.buscar_usuario("ADM001"):
            self.repositorio.registrar_usuario(
                Administrador("ADM001", "ADM001", "admin@unsch.edu.pe", "clave-admin")
            )
        if not self.repositorio.buscar_periodo_academico("2026-II"):
            self.repositorio.registrar_periodo_academico(
                PeriodoAcademico("2026-II", date(2026, 9, 7), date(2026, 12, 26))
            )

        tipos = {
            "Código": (".py", ".zip"),
            "Reporte": (".pdf", ".tex", ".zip"),
            "Examen": (".pdf", ".zip"),
        }
        for nombre, extensiones in tipos.items():
            if not self.repositorio.buscar_tipo_recurso(nombre):
                self.repositorio.registrar_tipo_recurso(
                    TipoRecurso(f"TIP-{nombre.upper()}", nombre, extensiones)
                )
        if not self.repositorio.buscar_categoria("Apuntes"):
            self.repositorio.registrar_categoria(
                Categoria("CAT001", "Apuntes", "Material de estudio")
            )

    def registrar_estudiante(self, datos):
        codigo = datos.get("codigo", "").strip()
        correo = datos.get("correo", "").strip()
        contrasena = datos.get("contrasena", "")
        nombres = datos.get("nombres", "").strip()
        apellidos = datos.get("apellidos", "").strip()
        semestre = datos.get("semestre", "").strip()

        if not all((codigo, correo, contrasena, nombres, apellidos, semestre.isdigit())):
            return False, "Complete todos los campos correctamente."
        if len(contrasena) < 6:
            return False, "La contraseña debe tener al menos 6 caracteres."

        estudiante = Estudiante(f"EST-{codigo}", codigo, correo, contrasena, int(semestre))
        if not self.repositorio.registrar_usuario(estudiante):
            return False, "Use un correo @unsch.edu.pe y un código que no esté registrado."
        Perfil(f"PERF-{codigo}", estudiante, nombres, apellidos)
        return True, f"Registro correcto. Su identificador es {estudiante.usuario_id}."

    def iniciar_sesion(self, usuario_id, contrasena):
        usuario = self.repositorio.autenticar_usuario(usuario_id.strip(), contrasena)
        if not usuario:
            return None
        token = secrets.token_urlsafe(24)
        self.sesiones[token] = usuario.usuario_id
        return token

    def cerrar_sesion(self, token):
        usuario = self.usuario_por_token(token)
        if usuario:
            usuario.cerrar_sesion()
        self.sesiones.pop(token, None)

    def usuario_por_token(self, token):
        usuario_id = self.sesiones.get(token)
        return self.repositorio.buscar_usuario(usuario_id) if usuario_id else None

    def publicar_recurso(self, estudiante, datos, archivo):
        if not isinstance(estudiante, Estudiante) or not estudiante.sesion_iniciada:
            return False, "Debe iniciar sesión como estudiante.", None

        curso = self.repositorio.buscar_curso(datos.get("curso", ""))
        tipo = self.repositorio.buscar_tipo_recurso(datos.get("tipo", ""))
        periodo = self.repositorio.buscar_periodo_academico(datos.get("periodo", ""))
        nombre_archivo = archivo.get("nombre", "") if archivo else ""
        contenido = archivo.get("contenido", b"") if archivo else b""

        if not curso or not tipo or not periodo:
            return False, "Seleccione un curso, tipo y periodo válidos.", None
        if not nombre_archivo or not contenido:
            return False, "Seleccione un archivo para publicar.", None

        recurso_id = f"REC-{len(self.repositorio.recursos) + 1:03d}"
        recurso = Recurso(
            recurso_id,
            datos.get("titulo", "").strip(),
            datos.get("descripcion", "").strip(),
            estudiante,
            curso,
            tipo.nombre,
            Path(nombre_archivo).name,
            len(contenido) / (1024 * 1024),
            periodo,
            tipo,
        )

        if not self.repositorio.publicar_recurso(recurso):
            return False, "Archivo inválido: revise formato, tipo y límite de 20 MB.", None

        categoria = self.repositorio.buscar_categoria(datos.get("categoria", ""))
        if categoria:
            categoria.agregar_recurso(recurso)

        self.directorio_subidas.mkdir(parents=True, exist_ok=True)
        ruta = self.directorio_subidas / f"{recurso_id}_{recurso.nombre_archivo}"
        ruta.write_bytes(contenido)
        recurso.archivo_adjunto.asignar_ruta(str(ruta))
        return True, "Recurso publicado correctamente.", recurso

    def moderar_recurso(self, administrador, recurso_id, motivo):
        recurso = next((item for item in self.repositorio.recursos if item.recurso_id == recurso_id), None)
        if not recurso:
            return False, "No se encontró el recurso indicado."
        accion = AccionModeracion(
            f"MOD-{len(self.repositorio.acciones_moderacion) + 1:03d}",
            administrador,
            recurso,
            motivo,
        )
        if self.repositorio.registrar_accion_moderacion(accion):
            return True, "Recurso ocultado y autor notificado."
        return False, "No se pudo moderar el recurso."

    def registrar_categoria(self, datos):
        nombre = datos.get("nombre", "").strip()
        descripcion = datos.get("descripcion", "").strip()
        categoria = Categoria(f"CAT-{len(self.repositorio.categorias) + 1:03d}", nombre, descripcion)
        if self.repositorio.registrar_categoria(categoria):
            return True, "Categoría registrada correctamente."
        return False, "La categoría no es válida o ya existe."


class ManejadorWeb(BaseHTTPRequestHandler):
    """Manejador HTTP sin dependencias externas para la demostración local."""

    aplicacion = None

    def do_GET(self):
        ruta, parametros = self._ruta_y_parametros()
        usuario = self._usuario_actual()

        if ruta == "/":
            self._enviar_html(self._pagina_inicio(usuario, parametros.get("mensaje", [""])[0]))
        elif ruta == "/registro":
            self._enviar_html(self._pagina_registro(usuario, parametros.get("mensaje", [""])[0]))
        elif ruta == "/login":
            self._enviar_html(self._pagina_login(usuario, parametros.get("mensaje", [""])[0]))
        elif ruta == "/buscar":
            self._enviar_html(self._pagina_busqueda(usuario, parametros))
        elif ruta == "/panel":
            if not usuario:
                self._redirigir("/login", "Inicie sesión para acceder al panel.")
            else:
                self._enviar_html(self._pagina_panel(usuario, parametros.get("mensaje", [""])[0]))
        elif ruta == "/descargar":
            self._descargar(usuario, parametros.get("id", [""])[0])
        elif ruta == "/salir":
            self.aplicacion.cerrar_sesion(self._token_sesion())
            self._redirigir("/", "Sesión cerrada.", borrar_cookie=True)
        else:
            self._enviar_html(self._pagina_error("Página no encontrada."), HTTPStatus.NOT_FOUND)

    def do_POST(self):
        ruta, _ = self._ruta_y_parametros()
        datos, archivo = self._leer_formulario()
        usuario = self._usuario_actual()

        if ruta == "/registro":
            exito, mensaje = self.aplicacion.registrar_estudiante(datos)
            self._redirigir("/login" if exito else "/registro", mensaje)
        elif ruta == "/login":
            token = self.aplicacion.iniciar_sesion(datos.get("usuario_id", ""), datos.get("contrasena", ""))
            if token:
                self._redirigir("/panel", "Sesión iniciada correctamente.", token)
            else:
                self._redirigir("/login", "Credenciales inválidas o cuenta bloqueada.")
        elif ruta == "/publicar":
            exito, mensaje, _ = self.aplicacion.publicar_recurso(usuario, datos, archivo)
            self._redirigir("/panel", mensaje)
        elif ruta == "/categoria" and isinstance(usuario, Administrador):
            _, mensaje = self.aplicacion.registrar_categoria(datos)
            self._redirigir("/panel", mensaje)
        elif ruta == "/moderar" and isinstance(usuario, Administrador):
            _, mensaje = self.aplicacion.moderar_recurso(usuario, datos.get("recurso_id", ""), datos.get("motivo", ""))
            self._redirigir("/panel", mensaje)
        else:
            self._redirigir("/", "No tiene autorización para esa operación.")

    def _ruta_y_parametros(self):
        url = urlparse(self.path)
        return url.path, parse_qs(url.query)

    def _leer_formulario(self):
        contenido_tipo = self.headers.get("Content-Type", "")
        longitud = int(self.headers.get("Content-Length", "0"))
        contenido = self.rfile.read(longitud)
        if contenido_tipo.startswith("application/x-www-form-urlencoded"):
            datos = parse_qs(contenido.decode("utf-8"), keep_blank_values=True)
            return {clave: valores[0] for clave, valores in datos.items()}, None
        if contenido_tipo.startswith("multipart/form-data"):
            return self._leer_multipart(contenido, contenido_tipo)
        return {}, None

    def _leer_multipart(self, contenido, contenido_tipo):
        coincidencia = re.search(r"boundary=([^;]+)", contenido_tipo)
        if not coincidencia:
            return {}, None
        delimitador = b"--" + coincidencia.group(1).strip('"').encode()
        datos, archivo = {}, None
        for parte in contenido.split(delimitador)[1:-1]:
            parte = parte.lstrip(b"\r\n")
            if b"\r\n\r\n" not in parte:
                continue
            cabecera, valor = parte.split(b"\r\n\r\n", 1)
            if valor.endswith(b"\r\n"):
                valor = valor[:-2]
            texto_cabecera = cabecera.decode("utf-8", errors="replace")
            nombre = re.search(r'name="([^"]+)"', texto_cabecera)
            if not nombre:
                continue
            nombre_campo = nombre.group(1)
            nombre_archivo = re.search(r'filename="([^"]*)"', texto_cabecera)
            if nombre_archivo:
                archivo = {"nombre": nombre_archivo.group(1), "contenido": valor}
            else:
                datos[nombre_campo] = valor.decode("utf-8", errors="replace")
        return datos, archivo

    def _token_sesion(self):
        cookie = SimpleCookie(self.headers.get("Cookie"))
        return cookie.get("sesion").value if cookie.get("sesion") else ""

    def _usuario_actual(self):
        return self.aplicacion.usuario_por_token(self._token_sesion())

    def _redirigir(self, destino, mensaje="", token=None, borrar_cookie=False):
        separador = "&" if "?" in destino else "?"
        if mensaje:
            destino = f"{destino}{separador}{urlencode({'mensaje': mensaje})}"
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", destino)
        if token:
            self.send_header("Set-Cookie", f"sesion={token}; HttpOnly; SameSite=Lax; Path=/")
        if borrar_cookie:
            self.send_header("Set-Cookie", "sesion=; Max-Age=0; Path=/")
        self.end_headers()

    def _enviar_html(self, contenido, estado=HTTPStatus.OK):
        cuerpo = contenido.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _descargar(self, usuario, recurso_id):
        recurso = next((item for item in self.aplicacion.repositorio.recursos if item.recurso_id == recurso_id), None)
        if not usuario or not recurso or not recurso.visible or not recurso.archivo_adjunto.ruta_archivo:
            self._enviar_html(self._pagina_error("No puede descargar este recurso."), HTTPStatus.FORBIDDEN)
            return
        ruta = Path(recurso.archivo_adjunto.ruta_archivo)
        if not ruta.is_file():
            self._enviar_html(self._pagina_error("El archivo local ya no está disponible."), HTTPStatus.NOT_FOUND)
            return
        contenido = ruta.read_bytes()
        tipo_mime = guess_type(ruta.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", tipo_mime)
        self.send_header("Content-Disposition", f'attachment; filename="{ruta.name}"')
        self.send_header("Content-Length", str(len(contenido)))
        self.end_headers()
        self.wfile.write(contenido)

    def _layout(self, titulo, cuerpo, usuario=None, mensaje=""):
        navegacion = '<a href="/">Inicio</a><a href="/buscar">Buscar</a>'
        if usuario:
            navegacion += '<a href="/panel">Mi panel</a><a href="/salir">Cerrar sesión</a>'
        else:
            navegacion += '<a href="/login">Iniciar sesión</a><a href="/registro">Registrarse</a>'
        aviso = f'<p class="aviso">{escape(mensaje)}</p>' if mensaje else ""
        return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)} | Repositorio UNSCH</title><style>

:root {{ color-scheme:light; --wine:#650b20; --wine-dark:#440817; --gold:#cfad68; --ink:#292426; --muted:#786d70; --line:#e9e1df; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#fcfaf8; color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; line-height:1.6; }}
a {{ color:var(--wine); text-underline-offset:4px; }}
header {{ background:var(--wine-dark); border-bottom:3px solid var(--gold); }}
.header-inner {{ width:min(1120px,92%); min-height:94px; margin:auto; display:flex; align-items:center; justify-content:space-between; gap:24px; }}
.brand {{ display:flex; align-items:center; gap:16px; text-decoration:none; color:#fff; }}
.brand img {{ width:84px; height:64px; object-fit:contain; }}
.brand strong {{ display:block; font-size:1.05rem; font-weight:650; letter-spacing:-.02em; }}
.brand small {{ display:block; color:#dccbcf; font-size:.75rem; }}
nav {{ display:flex; flex-wrap:wrap; gap:6px; }}
nav a {{ color:#f1e9eb; text-decoration:none; padding:9px 12px; border-radius:6px; font-size:.88rem; }}
nav a:hover,nav a:focus-visible {{ background:#ffffff12; color:#f3d38e; }}
main {{ width:min(1060px,92%); margin:40px auto 80px; }}
h2,h3 {{ line-height:1.25; letter-spacing:-.025em; }}
h2 {{ color:var(--wine); font-size:1.65rem; }}
h3 {{ font-size:1.1rem; }}
.hero {{ padding:clamp(32px,6vw,72px) 0 44px; border-bottom:1px solid var(--line); }}
.eyebrow {{ font-size:.72rem; text-transform:uppercase; font-weight:750; letter-spacing:.14em; color:var(--wine); }}
.hero h2 {{ font-size:clamp(2.3rem,5vw,3.8rem); font-weight:650; max-width:780px; margin:18px 0; letter-spacing:-.055em; }}
.hero p {{ max-width:600px; color:var(--muted); font-size:1.06rem; }}
.tarjetas {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr)); gap:20px; margin-bottom:28px; }}
.tarjeta,form,.tabla {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:24px; margin-bottom:16px; }}
.tarjeta h3 {{ margin:0 0 10px; color:var(--wine); }}
.tarjeta p {{ margin:8px 0; }}
.stats {{ display:flex; flex-wrap:wrap; gap:clamp(24px,6vw,72px); padding:28px 0; border-bottom:1px solid var(--line); }}
.stats .tarjeta {{ padding:0; margin:0; border:0; background:transparent; }}
.stats .tarjeta h3 {{ font-size:1.55rem; margin:0; font-weight:650; }}
.stats .tarjeta p {{ color:var(--muted); font-size:.82rem; margin:2px 0; }}
.section-heading {{ display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; margin:40px 0 20px; }}
.section-heading h2 {{ margin:0; }}
.section-heading a {{ font-size:.85rem; }}
label {{ display:block; margin:16px 0 6px; font-size:.9rem; font-weight:600; }}
input,select,textarea {{ width:100%; padding:12px 14px; border:1px solid #d9cdcf; border-radius:6px; background:#fff; color:var(--ink); font:inherit; }}
textarea {{ min-height:100px; }}
input:focus,select:focus,textarea:focus {{ outline:3px solid #cfad684d; border-color:var(--wine); }}
button,.boton {{ background:var(--wine); color:#fff; padding:11px 19px; border:1px solid transparent; border-radius:6px; display:inline-block; text-decoration:none; font:inherit; font-size:.9rem; font-weight:600; margin-top:12px; cursor:pointer; }}
button:hover,.boton:hover {{ background:var(--wine-dark); }}
a:focus-visible,button:focus-visible {{ outline:3px solid var(--gold); outline-offset:3px; }}
.aviso {{ background:#fbf4e4; border:1px solid #e6d6af; border-radius:6px; padding:14px; }}
table {{ width:100%; border-collapse:collapse; background:#fff; }}
th,td {{ padding:12px; border-bottom:1px solid var(--line); text-align:left; font-size:.9rem; }}
th {{ background:#f5eeee; color:var(--wine); }}
.etiqueta {{ display:inline-block; background:#f5eeee; color:var(--wine); padding:3px 9px; border-radius:4px; font-size:.75rem; }}
footer {{ border-top:1px solid var(--line); padding:26px; color:var(--muted); text-align:center; font-size:.78rem; }}
@media(max-width:680px) {{ .header-inner {{ flex-direction:column; align-items:flex-start; padding:16px 0; gap:12px; }} .brand img {{ width:65px; height:52px; }} nav {{ gap:0; }} nav a {{ padding:8px; font-size:.83rem; }} main {{ margin-top:16px; }} .hero {{ padding-top:30px; }} .stats {{ gap:25px; }} table {{ display:block; overflow-x:auto; }} }}
</style></head><body><header><div class="header-inner"><a class="brand" href="/"><img src="https://upload.wikimedia.org/wikipedia/commons/8/8e/Logo_UNSCH.png" alt="Logo de la Universidad Nacional de San Cristóbal de Huamanga"><span><strong>Repositorio académico</strong><small>Ingeniería de Sistemas · UNSCH</small></span></a><nav aria-label="Navegación principal">{navegacion}</nav></div></header><main>{aviso}{cuerpo}</main><footer>Proyecto académico de Programación Orientada a Objetos · UNSCH</footer></body></html>"""

    def _pagina_inicio(self, usuario, mensaje):
        recursos = [recurso for recurso in self.aplicacion.repositorio.recursos if recurso.visible]
        lista = "".join(self._tarjeta_recurso(recurso, usuario) for recurso in recursos[-4:]) or "<p>Aún no hay recursos publicados.</p>"
        cuerpo = f"""
<section class="hero"><span class="eyebrow">Compartimos conocimiento</span><h2>El conocimiento se comparte.</h2><p>Materiales de Ingeniería de Sistemas para aprender, crear y avanzar juntos.</p><a class="boton" href="/buscar">Explorar recursos →</a></section>
<section class="tarjetas stats" aria-label="Resumen del repositorio"><div class="tarjeta"><h3>{len(self.aplicacion.repositorio.usuarios)}</h3><p>Usuarios registrados</p></div><div class="tarjeta"><h3>{len(recursos)}</h3><p>Recursos visibles</p></div><div class="tarjeta"><h3>{len(self.aplicacion.repositorio.categorias)}</h3><p>Categorías</p></div></section>
<div class="section-heading"><h2>Últimos recursos</h2><a href="/buscar">Ver todos los recursos →</a></div><section class="tarjetas">{lista}</section>"""
        return self._layout("Inicio", cuerpo, usuario, mensaje)

    def _pagina_registro(self, usuario, mensaje):
        cuerpo = """<h2>Registro de estudiante</h2><form method="post" action="/registro">
<label>Código de estudiante</label><input name="codigo" required>
<label>Nombres</label><input name="nombres" required><label>Apellidos</label><input name="apellidos" required>
<label>Correo institucional</label><input type="email" name="correo" placeholder="nombre@unsch.edu.pe" required>
<label>Contraseña</label><input type="password" name="contrasena" minlength="6" required>
<label>Semestre actual</label><input type="number" name="semestre" min="1" required>
<button>Crear cuenta</button></form>"""
        return self._layout("Registro", cuerpo, usuario, mensaje)

    def _pagina_login(self, usuario, mensaje):
        cuerpo = """<h2>Inicio de sesión</h2><form method="post" action="/login">
<label>Identificador</label><input name="usuario_id" placeholder="EST-20251001 o ADM001" required>
<label>Contraseña</label><input type="password" name="contrasena" required><button>Ingresar</button>
<p><small>Cuenta de demostración: <b>ADM001</b> / <b>clave-admin</b></small></p></form>"""
        return self._layout("Iniciar sesión", cuerpo, usuario, mensaje)

    def _pagina_busqueda(self, usuario, parametros):
        valores = {clave: parametros.get(clave, [""])[0] for clave in ("texto", "curso", "periodo", "tipo")}
        filtro = FiltroBusqueda(valores["texto"], valores["curso"], valores["periodo"], valores["tipo"])
        resultados = self.aplicacion.repositorio.filtrar_recursos(filtro)
        cursos = self._opciones(self.aplicacion.repositorio.cursos, "codigo", "nombre", valores["curso"])
        periodos = self._opciones(self.aplicacion.repositorio.periodos_academicos, "codigo", "codigo", valores["periodo"])
        tipos = self._opciones(self.aplicacion.repositorio.tipos_recurso, "nombre", "nombre", valores["tipo"])
        tarjetas = "".join(self._tarjeta_recurso(recurso, usuario) for recurso in resultados) or "<p>No se encontraron recursos.</p>"
        cuerpo = f"""<h2>Búsqueda de recursos</h2><form method="get" action="/buscar"><label>Palabra clave</label><input name="texto" value="{escape(valores['texto'])}">
<label>Curso</label><select name="curso"><option value="">Todos</option>{cursos}</select><label>Periodo</label><select name="periodo"><option value="">Todos</option>{periodos}</select>
<label>Tipo</label><select name="tipo"><option value="">Todos</option>{tipos}</select><button>Buscar</button></form><section class="tarjetas">{tarjetas}</section>"""
        return self._layout("Buscar", cuerpo, usuario)

    def _pagina_panel(self, usuario, mensaje):
        if isinstance(usuario, Estudiante):
            return self._pagina_panel_estudiante(usuario, mensaje)
        return self._pagina_panel_administrador(usuario, mensaje)

    def _pagina_panel_estudiante(self, estudiante, mensaje):
        cursos = self._opciones(self.aplicacion.repositorio.cursos, "codigo", "nombre")
        periodos = self._opciones(self.aplicacion.repositorio.periodos_academicos, "codigo", "codigo")
        tipos = self._opciones(self.aplicacion.repositorio.tipos_recurso, "nombre", "nombre")
        categorias = self._opciones(self.aplicacion.repositorio.categorias, "nombre", "nombre")
        perfil = estudiante.perfil.ver_perfil() if estudiante.perfil else {"nombres": estudiante.nombre_completo, "apellidos": ""}
        recursos = "".join(self._tarjeta_recurso(recurso, estudiante) for recurso in estudiante.recursos_publicados) or "<p>Aún no publicó recursos.</p>"
        notificaciones = "".join(f"<li>{escape(aviso)}</li>" for aviso in estudiante.notificaciones) or "<li>Sin notificaciones.</li>"
        cuerpo = f"""<h2>Panel de estudiante</h2><section class="tarjetas"><div class="tarjeta"><h3>Perfil</h3><p>{escape(perfil['nombres'])} {escape(perfil['apellidos'])}</p><p class="etiqueta">Semestre {estudiante.semestre}</p></div>
<div class="tarjeta"><h3>Notificaciones</h3><ul>{notificaciones}</ul></div></section>
<h3>Publicar recurso</h3><form method="post" action="/publicar" enctype="multipart/form-data"><label>Título</label><input name="titulo" required><label>Descripción</label><textarea name="descripcion" required></textarea>
<label>Curso</label><select name="curso" required>{cursos}</select><label>Periodo</label><select name="periodo" required>{periodos}</select><label>Tipo</label><select name="tipo" required>{tipos}</select>
<label>Categoría</label><select name="categoria"><option value="">Sin categoría</option>{categorias}</select><label>Archivo</label><input type="file" name="archivo" accept=".py,.tex,.pdf,.zip" required>
<p><small>Formatos: .py, .tex, .pdf, .zip. Tamaño máximo: 20 MB.</small></p><button>Publicar</button></form><h3>Mis recursos</h3><section class="tarjetas">{recursos}</section>"""
        return self._layout("Panel de estudiante", cuerpo, estudiante, mensaje)

    def _pagina_panel_administrador(self, administrador, mensaje):
        categorias = "".join(f"<li>{escape(categoria.nombre)} - {escape(categoria.descripcion)}</li>" for categoria in self.aplicacion.repositorio.categorias) or "<li>Sin categorías.</li>"
        opciones_recursos = "".join(f'<option value="{escape(recurso.recurso_id)}">{escape(recurso.recurso_id)} - {escape(recurso.titulo)}</option>' for recurso in self.aplicacion.repositorio.recursos if recurso.visible)
        usuarios = "".join(f"<tr><td>{escape(item.usuario_id)}</td><td>{escape(item.obtener_rol())}</td><td>{'Activo' if item.activo else 'Bloqueado'}</td></tr>" for item in self.aplicacion.repositorio.usuarios)
        acciones = "".join(f"<li>{escape(item.recurso.recurso_id)}: {escape(item.motivo)}</li>" for item in self.aplicacion.repositorio.acciones_moderacion) or "<li>Sin acciones.</li>"
        cuerpo = f"""<h2>Panel de administrador</h2><section class="tarjetas"><div class="tarjeta"><h3>Categorías</h3><ul>{categorias}</ul></div><div class="tarjeta"><h3>Moderación registrada</h3><ul>{acciones}</ul></div></section>
<section class="tarjetas"><form method="post" action="/categoria"><h3>Nueva categoría</h3><label>Nombre</label><input name="nombre" required><label>Descripción</label><input name="descripcion"><button>Registrar categoría</button></form>
<form method="post" action="/moderar"><h3>Ocultar recurso</h3><label>Recurso</label><select name="recurso_id" required>{opciones_recursos}</select><label>Motivo</label><textarea name="motivo" required></textarea><button>Aplicar moderación</button></form></section>
<h3>Usuarios</h3><table><tr><th>ID</th><th>Rol</th><th>Estado</th></tr>{usuarios}</table>"""
        return self._layout("Panel administrativo", cuerpo, administrador, mensaje)

    def _pagina_error(self, mensaje):
        return self._layout("Error", f"<section class='tarjeta'><h2>Error</h2><p>{escape(mensaje)}</p><a class='boton secundario' href='/'>Volver</a></section>")

    def _tarjeta_recurso(self, recurso, usuario):
        categorias = ", ".join(categoria.nombre for categoria in recurso.categorias) or "Sin categoría"
        enlace_descarga = f'<a class="boton" href="/descargar?id={escape(recurso.recurso_id)}">Descargar</a>' if usuario else '<a class="boton secundario" href="/login">Inicie sesión para descargar</a>'
        return f"""<article class="tarjeta"><h3>{escape(recurso.titulo)}</h3><p>{escape(recurso.descripcion)}</p><p><span class="etiqueta">{escape(recurso.curso.codigo)}</span> <span class="etiqueta">{escape(recurso.tipo_aporte)}</span></p>
<p><small>{escape(recurso.nombre_archivo)} · {recurso.tamanio_mb:.2f} MB · {escape(categorias)}</small></p>{enlace_descarga}</article>"""

    @staticmethod
    def _opciones(objetos, atributo_valor, atributo_texto, seleccionado=""):
        opciones = []
        for objeto in objetos:
            valor = str(getattr(objeto, atributo_valor))
            texto = str(getattr(objeto, atributo_texto))
            marca = " selected" if valor.lower() == seleccionado.lower() else ""
            opciones.append(f'<option value="{escape(valor)}"{marca}>{escape(texto)}</option>')
        return "".join(opciones)

    def log_message(self, formato, *argumentos):
        """Evita que cada petición ensucie la demostración de terminal."""


def crear_servidor(host="127.0.0.1", puerto=8000, directorio_subidas=None):
    aplicacion = AplicacionWeb(directorio_subidas=directorio_subidas)
    aplicacion.preparar_datos_iniciales()

    class ManejadorConfigurado(ManejadorWeb):
        pass

    ManejadorConfigurado.aplicacion = aplicacion
    return ThreadingHTTPServer((host, puerto), ManejadorConfigurado)


def iniciar_servidor(host="127.0.0.1", puerto=8000):
    servidor = crear_servidor(host, puerto)
    print(f"Web local disponible en http://{host}:{puerto}")
    print("Presione Ctrl+C para detener el servidor.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        servidor.server_close()
