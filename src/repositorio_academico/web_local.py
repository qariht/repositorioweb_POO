"""Adaptador HTTP de la aplicación web local."""

from email import policy
from email.parser import BytesParser
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import logging
from mimetypes import guess_type
import re
from urllib.parse import parse_qs, quote, urlencode, urlparse

from .almacenamiento import ErrorAlmacenamiento, almacenamiento_desde_entorno
from .aplicacion_web import AplicacionWeb
from .archivo_adjunto import ArchivoAdjunto
from .filtro_busqueda import FiltroBusqueda
from .usuario import Administrador
from .vistas_web import VistasWeb


LOGGER = logging.getLogger(__name__)
MAXIMO_FORMULARIO = 64 * 1024
MAXIMO_CARGA = ArchivoAdjunto.TAMANIO_MAXIMO_MB * 1024 * 1024


class ManejadorWeb(BaseHTTPRequestHandler):
    """Manejador HTTP sin dependencias externas para la demostración local."""

    aplicacion = None

    def do_GET(self):
        """Atiende una consulta HTTP dentro del bloqueo compartido de la aplicación."""
        with self.aplicacion.bloqueo:
            self._atender_get()

    def _atender_get(self):
        """Selecciona la página o descarga solicitada y responde si la ruta no existe."""
        ruta, parametros = self._ruta_y_parametros()
        usuario = self._usuario_actual()
        vistas = self._vistas
        mensaje = parametros.get("mensaje", [""])[0]

        if ruta == "/":
            self._enviar_html(vistas.inicio(usuario, mensaje))
        elif ruta == "/registro":
            self._enviar_html(vistas.registro(usuario, mensaje))
        elif ruta == "/login":
            self._enviar_html(vistas.login(usuario, mensaje))
        elif ruta == "/buscar":
            valores = {clave: parametros.get(clave, [""])[0] for clave in ("texto", "curso", "periodo", "tipo")}
            filtro = FiltroBusqueda(valores["texto"], valores["curso"], valores["periodo"], valores["tipo"])
            resultados = self.aplicacion.repositorio.filtrar_recursos(filtro)
            self._enviar_html(vistas.busqueda(usuario, valores, resultados))
        elif ruta == "/panel":
            if not usuario:
                self._redirigir("/login", "Inicie sesión para acceder al panel.")
            else:
                seccion = parametros.get("seccion", ["resumen"])[0]
                self._enviar_html(vistas.panel(usuario, mensaje, seccion))
        elif ruta == "/descargar":
            self._descargar(usuario, parametros.get("id", [""])[0])
        elif ruta == "/salir":
            self.aplicacion.cerrar_sesion(self._token_sesion())
            self._redirigir("/", "Sesión cerrada.", borrar_cookie=True)
        else:
            self._enviar_html(vistas.error("Página no encontrada."), HTTPStatus.NOT_FOUND)

    def do_POST(self):
        """Lee el formulario, rechaza cuerpos inválidos y coordina los cambios bajo el bloqueo."""
        ruta, _ = self._ruta_y_parametros()
        try:
            datos, archivo = self._leer_formulario()
        except OverflowError:
            self.close_connection = True
            mensaje = "La solicitud excede el límite de carga de 20 MB."
            self._enviar_html(self._vistas.error(mensaje), HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return
        except ValueError:
            self.close_connection = True
            self._enviar_html(self._vistas.error("Formulario inválido."), HTTPStatus.BAD_REQUEST)
            return
        with self.aplicacion.bloqueo:
            self._atender_post(ruta, datos, archivo)

    def _atender_post(self, ruta, datos, archivo):
        """Despacha el formulario a la operación correspondiente y restringe las acciones administrativas."""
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
            self._redirigir("/panel?seccion=categorias", mensaje)
        elif ruta == "/moderar" and isinstance(usuario, Administrador):
            _, mensaje = self.aplicacion.moderar_recurso(usuario, datos.get("recurso_id", ""), datos.get("motivo", ""))
            self._redirigir("/panel?seccion=moderacion", mensaje)
        else:
            self._redirigir("/", "No tiene autorización para esa operación.")

    def _ruta_y_parametros(self):
        """Separa la ruta de la URL y sus parámetros de consulta."""
        url = urlparse(self.path)
        return url.path, parse_qs(url.query)

    def _leer_formulario(self):
        """Limita la cantidad de bytes y campos antes de interpretar el formulario recibido."""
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
        """Extrae los campos y un solo archivo, rechazando formatos o tamaños incompatibles."""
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
        """Extrae el token de la cookie sin asumir que el visitante ya inició sesión."""
        cookie = SimpleCookie(self.headers.get("Cookie"))
        return cookie.get("sesion").value if cookie.get("sesion") else ""

    def _usuario_actual(self):
        """Consulta la cuenta asociada a la cookie de esta petición."""
        return self.aplicacion.usuario_por_token(self._token_sesion())

    def _redirigir(self, destino, mensaje="", token=None, borrar_cookie=False):
        """Responde con una redirección y actualiza la cookie cuando cambia la sesión."""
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
        """Codifica la página en UTF-8 e informa su tamaño en la respuesta HTTP."""
        cuerpo = contenido.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _descargar(self, usuario, recurso_id):
        """Convierte los errores de acceso o almacenamiento en respuestas HTTP y entrega el adjunto permitido."""
        try:
            nombre, contenido = self.aplicacion.descargar_recurso(usuario, recurso_id)
        except PermissionError:
            self._enviar_html(self._vistas.error("No puede descargar este recurso."), HTTPStatus.FORBIDDEN)
            return
        except FileNotFoundError:
            self._enviar_html(self._vistas.error("El archivo ya no está disponible."), HTTPStatus.NOT_FOUND)
            return
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)
            self._enviar_html(
                self._vistas.error("El almacenamiento no está disponible. Vuelva a intentar."),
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

    @property
    def _vistas(self):
        """Presenta el estado actual de la aplicación, incluso después de una restauración."""
        return VistasWeb(self.aplicacion.repositorio, self.aplicacion.mostrar_clave_demo)

    def log_message(self, formato, *argumentos):
        """Evita que cada petición ensucie la demostración de terminal."""


def crear_servidor(host="127.0.0.1", puerto=8000, directorio_subidas=None, almacenamiento=None):
    """Prepara la aplicación y la asocia a un manejador propio de esta instancia del servidor."""
    almacenamiento = almacenamiento or almacenamiento_desde_entorno(directorio_subidas)
    aplicacion = AplicacionWeb(almacenamiento=almacenamiento)
    aplicacion.preparar_datos_iniciales()

    class ManejadorConfigurado(ManejadorWeb):
        """Asocia el manejador HTTP a una aplicación concreta."""
        pass

    ManejadorConfigurado.aplicacion = aplicacion
    return ThreadingHTTPServer((host, puerto), ManejadorConfigurado)


def iniciar_servidor(host="127.0.0.1", puerto=8000):
    """Arranca la web local y libera el servidor al detenerlo con el teclado."""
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
