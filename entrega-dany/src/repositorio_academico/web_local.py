"""Interfaz web local y operaciones del repositorio académico."""

from datetime import date
from email import policy
from email.parser import BytesParser
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape
import logging
from mimetypes import guess_type
from os import environ
from pathlib import PureWindowsPath
import re
import secrets
from threading import Lock
from urllib.parse import parse_qs, quote, urlencode, urlparse
from uuid import uuid4

from .accion_moderacion import AccionModeracion
from .almacenamiento import (
    AlmacenamientoLocal,
    ConflictoGuardado,
    ErrorAlmacenamiento,
    GuardadoIncierto,
    almacenamiento_desde_entorno,
)
from .archivo_adjunto import ArchivoAdjunto
from .categoria import Categoria
from .curso import Curso
from .estado_repositorio import capturar_estado, restaurar_repositorio
from .filtro_busqueda import FiltroBusqueda
from .periodo_academico import PeriodoAcademico
from .perfil import Perfil
from .recurso import Recurso
from .repositorio import RepositorioAcademico
from .tipo_recurso import TipoRecurso
from .usuario import Administrador, Estudiante, Usuario


LOGGER = logging.getLogger(__name__)
MENSAJE_GUARDADO = "No se pudo guardar el cambio. Recargue la página y compruebe el resultado."
MAXIMO_FORMULARIO = 64 * 1024
MAXIMO_CARGA = ArchivoAdjunto.TAMANIO_MAXIMO_MB * 1024 * 1024


class AplicacionWeb:
    """Servicio de aplicación que conecta la web con el modelo POO."""

    def __init__(self, repositorio=None, directorio_subidas=None, almacenamiento=None):
        self.repositorio = repositorio or RepositorioAcademico("Repositorio Web Académico UNSCH")
        self.sesiones = {}
        self.bloqueo = Lock()
        self.almacenamiento = almacenamiento or AlmacenamientoLocal(directorio_subidas)
        self.mostrar_clave_demo = (
            isinstance(self.almacenamiento, AlmacenamientoLocal)
            and not environ.get("REPOSITORIO_CLAVE_ADMIN")
        )
        estado = self.almacenamiento.cargar_estado()
        if estado is not None:
            self.repositorio = self._restaurar_estado(estado)

    @staticmethod
    def _restaurar_estado(estado, sesiones_activas=()):
        try:
            return restaurar_repositorio(estado, sesiones_activas)
        except (KeyError, ValueError, TypeError, AttributeError) as error:
            raise ErrorAlmacenamiento("Los datos guardados tienen un formato incompatible.") from error

    def _guardar_cambio(self, anterior, archivo=None):
        try:
            self.almacenamiento.guardar_estado(capturar_estado(self.repositorio))
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)
            sesiones_activas = {
                usuario.usuario_id for usuario in self.repositorio.usuarios if usuario.sesion_iniciada
            }
            self.repositorio = self._restaurar_estado(anterior, sesiones_activas)
            if isinstance(error, (ConflictoGuardado, GuardadoIncierto)):
                try:
                    estado = self.almacenamiento.cargar_estado()
                    if estado is not None:
                        self.repositorio = self._restaurar_estado(estado, sesiones_activas)
                except ErrorAlmacenamiento as error_lectura:
                    LOGGER.warning("%s", error_lectura)
            if archivo and not isinstance(error, GuardadoIncierto):
                self._retirar_adjunto(archivo)
            return False
        return True

    def _retirar_adjunto(self, archivo):
        try:
            self.almacenamiento.eliminar_archivo(archivo)
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)

    def preparar_datos_iniciales(self):
        if not self.repositorio.buscar_curso("IS-282"):
            self.repositorio.registrar_curso(Curso("IS-282", "Programación Orientada a Objetos"))
        if not self.repositorio.buscar_curso("IS-281"):
            self.repositorio.registrar_curso(Curso("IS-281", "Estructura de Datos"))
        if not self.repositorio.buscar_usuario("ADM001"):
            clave_admin = "clave-admin" if self.mostrar_clave_demo else environ.get("REPOSITORIO_CLAVE_ADMIN", "")
            if not self.mostrar_clave_demo and (len(clave_admin) < 12 or clave_admin == "clave-admin"):
                raise ErrorAlmacenamiento("Configure REPOSITORIO_CLAVE_ADMIN con al menos 12 caracteres.")
            self.repositorio.registrar_usuario(
                Administrador("ADM001", "ADM001", "admin@unsch.edu.pe", clave_admin)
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

        if not all((codigo, correo, contrasena, nombres, apellidos, semestre.isdecimal())):
            return False, "Complete todos los campos correctamente."
        if len(semestre) > 2 or int(semestre) < 1:
            return False, "Ingrese un semestre válido."
        if len(contrasena) < 6:
            return False, "La contraseña debe tener al menos 6 caracteres."
        if not Usuario.correo_es_institucional(correo) or self.repositorio.buscar_usuario(f"EST-{codigo}"):
            return False, "Use un correo @unsch.edu.pe y un código que no esté registrado."

        estudiante = Estudiante(f"EST-{codigo}", codigo, correo, contrasena, int(semestre))
        anterior = capturar_estado(self.repositorio)
        if not self.repositorio.registrar_usuario(estudiante):
            return False, "Use un correo @unsch.edu.pe y un código que no esté registrado."
        Perfil(f"PERF-{codigo}", estudiante, nombres, apellidos)
        if not self._guardar_cambio(anterior):
            return False, MENSAJE_GUARDADO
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
        self.sesiones.pop(token, None)
        if usuario and usuario.usuario_id not in self.sesiones.values():
            usuario.cerrar_sesion()

    def usuario_por_token(self, token):
        usuario_id = self.sesiones.get(token)
        usuario = self.repositorio.buscar_usuario(usuario_id) if usuario_id else None
        return usuario if usuario and usuario.activo and usuario.sesion_iniciada else None

    def publicar_recurso(self, estudiante, datos, archivo):
        if (
            not isinstance(estudiante, Estudiante) or not estudiante.sesion_iniciada
            or self.repositorio.buscar_usuario(estudiante.usuario_id) is not estudiante
        ):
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
        titulo = datos.get("titulo", "").strip()
        descripcion = datos.get("descripcion", "").strip()
        if not titulo or not descripcion:
            return False, "Complete el título y la descripción.", None

        recurso_id = f"REC-{len(self.repositorio.recursos) + 1:03d}"
        recurso = Recurso(
            recurso_id,
            titulo,
            descripcion,
            estudiante,
            curso,
            tipo.nombre,
            PureWindowsPath(nombre_archivo).name,
            len(contenido) / (1024 * 1024),
            periodo,
            tipo,
        )

        if not recurso.puede_publicarse():
            return False, "Archivo inválido: revise formato, tipo y límite de 20 MB.", None

        anterior = capturar_estado(self.repositorio)
        clave = f"{uuid4().hex}{recurso.archivo_adjunto.extension}"
        try:
            ubicacion = self.almacenamiento.guardar_archivo(clave, contenido)
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)
            return False, "No se pudo guardar el archivo. Vuelva a intentar.", None
        recurso.archivo_adjunto.asignar_ruta(ubicacion)
        if not self.repositorio.publicar_recurso(recurso):
            self._retirar_adjunto(ubicacion)
            return False, "No se pudo publicar este recurso.", None
        categoria = self.repositorio.buscar_categoria(datos.get("categoria", ""))
        if categoria:
            categoria.agregar_recurso(recurso)
        if not self._guardar_cambio(anterior, ubicacion):
            return False, MENSAJE_GUARDADO, None
        return True, "Recurso publicado correctamente.", recurso

    def descargar_recurso(self, usuario, recurso_id):
        if (
            not usuario or not usuario.activo or not usuario.sesion_iniciada
            or self.repositorio.buscar_usuario(usuario.usuario_id) is not usuario
        ):
            raise PermissionError
        recurso = next((item for item in self.repositorio.recursos if item.recurso_id == recurso_id), None)
        if not recurso or not recurso.visible:
            raise PermissionError
        ubicacion = recurso.archivo_adjunto.ruta_archivo
        if not ubicacion:
            raise FileNotFoundError
        return recurso.nombre_archivo, self.almacenamiento.leer_archivo(ubicacion)

    def moderar_recurso(self, administrador, recurso_id, motivo):
        if (
            not isinstance(administrador, Administrador)
            or self.repositorio.buscar_usuario(administrador.usuario_id) is not administrador
        ):
            return False, "No tiene autorización para moderar."
        recurso = next((item for item in self.repositorio.recursos if item.recurso_id == recurso_id), None)
        if not recurso or not recurso.visible:
            return False, "No se encontró un recurso visible con ese identificador."
        accion = AccionModeracion(
            f"MOD-{len(self.repositorio.acciones_moderacion) + 1:03d}",
            administrador,
            recurso,
            motivo,
        )
        anterior = capturar_estado(self.repositorio)
        if self.repositorio.registrar_accion_moderacion(accion):
            if not self._guardar_cambio(anterior):
                return False, MENSAJE_GUARDADO
            return True, "Recurso ocultado y autor notificado."
        return False, "No se pudo moderar el recurso."

    def registrar_categoria(self, datos):
        nombre = datos.get("nombre", "").strip()
        descripcion = datos.get("descripcion", "").strip()
        categoria = Categoria(f"CAT-{len(self.repositorio.categorias) + 1:03d}", nombre, descripcion)
        anterior = capturar_estado(self.repositorio)
        if self.repositorio.registrar_categoria(categoria):
            if not self._guardar_cambio(anterior):
                return False, MENSAJE_GUARDADO
            return True, "Categoría registrada correctamente."
        return False, "La categoría no es válida o ya existe."


class ManejadorWeb(BaseHTTPRequestHandler):
    """Manejador HTTP sin dependencias externas para la demostración local."""

    aplicacion = None

    def do_GET(self):
        with self.aplicacion.bloqueo:
            self._atender_get()

    def _atender_get(self):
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
        try:
            datos, archivo = self._leer_formulario()
        except OverflowError:
            self.close_connection = True
            mensaje = "La solicitud excede el límite de carga de 20 MB."
            self._enviar_html(self._pagina_error(mensaje), HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return
        except ValueError:
            self.close_connection = True
            self._enviar_html(self._pagina_error("Formulario inválido."), HTTPStatus.BAD_REQUEST)
            return
        with self.aplicacion.bloqueo:
            self._atender_post(ruta, datos, archivo)

    def _atender_post(self, ruta, datos, archivo):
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
        es_multipart = contenido_tipo.startswith("multipart/form-data")
        longitud = int(self.headers.get("Content-Length", "0"))
        if longitud < 0 or self.headers.get("Transfer-Encoding"):
            raise ValueError
        limite = MAXIMO_CARGA + MAXIMO_FORMULARIO if es_multipart else MAXIMO_FORMULARIO
        if longitud > limite:
            raise OverflowError
        contenido = self.rfile.read(longitud)
        if contenido_tipo.startswith("application/x-www-form-urlencoded"):
            datos = parse_qs(contenido.decode("utf-8"), keep_blank_values=True, max_num_fields=20)
            return {clave: valores[0] for clave, valores in datos.items()}, None
        if es_multipart:
            return self._leer_multipart(contenido, contenido_tipo)
        return {}, None

    def _leer_multipart(self, contenido, contenido_tipo):
        mensaje = BytesParser(policy=policy.default).parsebytes(
            f"Content-Type: {contenido_tipo}\r\n\r\n".encode("ascii") + contenido
        )
        if not mensaje.is_multipart() or mensaje.defects:
            raise ValueError
        datos, archivo = {}, None
        for parte in mensaje.iter_parts():
            if parte.get_content_disposition() != "form-data" or parte.is_multipart():
                continue
            campo = parte.get_param("name", header="Content-Disposition")
            valor = parte.get_payload(decode=True)
            nombre = parte.get_filename()
            if campo == "archivo" and nombre is not None:
                if archivo:
                    raise ValueError
                if len(valor) > MAXIMO_CARGA:
                    raise OverflowError
                archivo = {"nombre": nombre, "contenido": valor}
            elif campo and nombre is None:
                if len(valor) > MAXIMO_FORMULARIO:
                    raise OverflowError
                datos[campo] = valor.decode("utf-8")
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
        try:
            nombre, contenido = self.aplicacion.descargar_recurso(usuario, recurso_id)
        except PermissionError:
            self._enviar_html(self._pagina_error("No puede descargar este recurso."), HTTPStatus.FORBIDDEN)
            return
        except FileNotFoundError:
            self._enviar_html(self._pagina_error("El archivo ya no está disponible."), HTTPStatus.NOT_FOUND)
            return
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)
            self._enviar_html(
                self._pagina_error("El almacenamiento no está disponible. Vuelva a intentar."),
                HTTPStatus.SERVICE_UNAVAILABLE,
            )
            return
        tipo_mime = guess_type(nombre)[0] or "application/octet-stream"
        nombre_ascii = re.sub(r"[^a-zA-Z0-9._-]", "_", nombre)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", tipo_mime)
        self.send_header(
            "Content-Disposition", f'attachment; filename="{nombre_ascii}"; filename*=UTF-8\'\'{quote(nombre, safe="")}'
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "private, no-store")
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
* {{ box-sizing: border-box; }} body {{ margin:0; font-family:Arial,sans-serif; background:#f3f4f6; color:#1f2937; }}
header {{ background:#173f5f; color:#fff; padding:18px 7%; }} header h1 {{ margin:0; font-size:1.35rem; }}
nav {{ margin-top:12px; display:flex; gap:14px; flex-wrap:wrap; }} nav a {{ color:#fff; text-decoration:none; font-size:.92rem; }}
main {{ width:min(1000px, 92%); margin:24px auto 50px; }} .tarjetas {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:14px; }}
.tarjeta, form, .tabla {{ background:#fff; border:1px solid #d1d5db; border-radius:5px; padding:18px; margin-bottom:18px; box-shadow:0 1px 2px #0000000d; }}
.tarjeta h3 {{ margin-top:0; color:#173f5f; }} label {{ display:block; margin:10px 0 4px; font-weight:700; font-size:.92rem; }}
input, select, textarea {{ width:100%; padding:9px; border:1px solid #9ca3af; border-radius:3px; font:inherit; }} textarea {{ min-height:75px; }}
button, .boton {{ background:#e05a47; color:#fff; border:0; border-radius:3px; padding:10px 14px; cursor:pointer; text-decoration:none; display:inline-block; margin-top:12px; }}
.secundario {{ background:#173f5f; }} .aviso {{ background:#fff3cd; border:1px solid #f0d98a; padding:11px; border-radius:4px; }}
table {{ width:100%; border-collapse:collapse; background:#fff; }} th,td {{ border:1px solid #d1d5db; padding:9px; text-align:left; font-size:.9rem; }} th {{ background:#e7eef3; }}
.etiqueta {{ background:#e7eef3; border-radius:12px; padding:3px 8px; font-size:.8rem; display:inline-block; }} footer {{ text-align:center; color:#6b7280; font-size:.85rem; padding:24px; }}
</style></head><body><header><h1>Repositorio Web Académico - UNSCH</h1><nav>{navegacion}</nav></header><main>{aviso}{cuerpo}</main><footer>Proyecto final de Programación Orientada a Objetos</footer></body></html>"""

    def _pagina_inicio(self, usuario, mensaje):
        recursos = [recurso for recurso in self.aplicacion.repositorio.recursos if recurso.visible]
        lista = "".join(self._tarjeta_recurso(recurso, usuario) for recurso in recursos[-4:]) or "<p>Aún no hay recursos publicados.</p>"
        cuerpo = f"""
<section class="tarjeta"><h2>Materiales de Ingeniería de Sistemas</h2>
<p><a class="boton secundario" href="/buscar">Explorar recursos</a></p></section>
<section class="tarjetas"><div class="tarjeta"><h3>{len(self.aplicacion.repositorio.usuarios)}</h3><p>Usuarios registrados</p></div>
<div class="tarjeta"><h3>{len(recursos)}</h3><p>Recursos visibles</p></div><div class="tarjeta"><h3>{len(self.aplicacion.repositorio.categorias)}</h3><p>Categorías</p></div></section>
<h2>Últimos recursos</h2><section class="tarjetas">{lista}</section>"""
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
        ayuda = ""
        if self.aplicacion.mostrar_clave_demo:
            ayuda = "<p><small>Cuenta local de demostración: <b>ADM001</b> / <b>clave-admin</b></small></p>"
        cuerpo = f"""<h2>Inicio de sesión</h2><form method="post" action="/login">
<label>Identificador</label><input name="usuario_id" placeholder="EST-20251001 o ADM001" required>
<label>Contraseña</label><input type="password" name="contrasena" required><button>Ingresar</button>
{ayuda}</form>"""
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


def crear_servidor(host="127.0.0.1", puerto=8000, directorio_subidas=None, almacenamiento=None):
    almacenamiento = almacenamiento or almacenamiento_desde_entorno(directorio_subidas)
    aplicacion = AplicacionWeb(almacenamiento=almacenamiento)
    aplicacion.preparar_datos_iniciales()

    class ManejadorConfigurado(ManejadorWeb):
        pass

    ManejadorConfigurado.aplicacion = aplicacion
    return ThreadingHTTPServer((host, puerto), ManejadorConfigurado)


def iniciar_servidor(host="127.0.0.1", puerto=8000):
    try:
        servidor = crear_servidor(host, puerto)
    except ErrorAlmacenamiento as error:
        raise SystemExit(str(error)) from None
    print(f"Web local disponible en http://{host}:{puerto}")
    print("Presione Ctrl+C para detener el servidor.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        servidor.server_close()
