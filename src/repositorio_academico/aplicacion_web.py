"""Operaciones de la aplicación y coordinación de la persistencia."""

from datetime import date
import logging
from os import environ
from pathlib import PureWindowsPath
import secrets
from threading import Lock
from uuid import uuid4

from .accion_moderacion import AccionModeracion
from .almacenamiento import AlmacenamientoLocal, ConflictoGuardado, ErrorAlmacenamiento, GuardadoIncierto
from .categoria import Categoria
from .curso import Curso
from .estado_repositorio import capturar_estado, restaurar_repositorio
from .periodo_academico import PeriodoAcademico
from .perfil import Perfil
from .recurso import Recurso
from .repositorio import RepositorioAcademico
from .tipo_recurso import TipoRecurso
from .usuario import Administrador, Estudiante, Usuario


LOGGER = logging.getLogger(__name__)
MENSAJE_GUARDADO = "No se pudo guardar el cambio. Recargue la página y compruebe el resultado."


class AplicacionWeb:
    """Servicio de aplicación que conecta la web con el modelo POO."""

    def __init__(self, repositorio=None, directorio_subidas=None, almacenamiento=None):
        """Prepara el estado inicial de AplicacionWeb y conserva sus datos dentro del objeto."""
        self._repositorio = repositorio or RepositorioAcademico("Repositorio Web Académico UNSCH")
        self._sesiones = {}
        self._bloqueo = Lock()
        self._almacenamiento = almacenamiento or AlmacenamientoLocal(directorio_subidas)
        self._mostrar_clave_demo = (
            isinstance(self._almacenamiento, AlmacenamientoLocal)
            and not environ.get("REPOSITORIO_CLAVE_ADMIN")
        )
        estado = self._almacenamiento.cargar_estado()
        if estado is not None:
            self._repositorio = self._restaurar_estado(estado)

    @staticmethod
    def _restaurar_estado(estado, sesiones_activas=()):
        """Traduce errores de reconstrucción en un mensaje de almacenamiento incompatible."""
        try:
            return restaurar_repositorio(estado, sesiones_activas)
        except (KeyError, ValueError, TypeError, AttributeError) as error:
            raise ErrorAlmacenamiento("Los datos guardados tienen un formato incompatible.") from error

    def _guardar_cambio(self, anterior, archivo=None):
        """Guarda el estado y revierte el cambio local si no se puede confirmar su persistencia."""
        try:
            self._almacenamiento.guardar_estado(capturar_estado(self._repositorio))
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)
            sesiones_activas = {
                usuario.usuario_id for usuario in self._repositorio.usuarios if usuario.sesion_iniciada
            }
            self._repositorio = self._restaurar_estado(anterior, sesiones_activas)
            if isinstance(error, (ConflictoGuardado, GuardadoIncierto)):
                try:
                    estado = self._almacenamiento.cargar_estado()
                    if estado is not None:
                        self._repositorio = self._restaurar_estado(estado, sesiones_activas)
                except ErrorAlmacenamiento as error_lectura:
                    LOGGER.warning("%s", error_lectura)
            if archivo and not isinstance(error, GuardadoIncierto):
                self._retirar_adjunto(archivo)
            return False
        return True

    def _retirar_adjunto(self, archivo):
        """Intenta retirar un adjunto incompleto y registra el fallo si el almacenamiento no responde."""
        try:
            self._almacenamiento.eliminar_archivo(archivo)
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)

    def preparar_datos_iniciales(self):
        """Crea los catálogos y la cuenta administrativa que faltan sin duplicar los existentes."""
        if not self._repositorio.buscar_curso("IS-282"):
            self._repositorio.registrar_curso(Curso("IS-282", "Programación Orientada a Objetos"))
        if not self._repositorio.buscar_curso("IS-281"):
            self._repositorio.registrar_curso(Curso("IS-281", "Estructura de Datos"))
        if not self._repositorio.buscar_usuario("ADM001"):
            clave_admin = "clave-admin" if self._mostrar_clave_demo else environ.get("REPOSITORIO_CLAVE_ADMIN", "")
            if not self._mostrar_clave_demo and (len(clave_admin) < 12 or clave_admin == "clave-admin"):
                raise ErrorAlmacenamiento("Configure REPOSITORIO_CLAVE_ADMIN con al menos 12 caracteres.")
            self._repositorio.registrar_usuario(
                Administrador("ADM001", "ADM001", "admin@unsch.edu.pe", clave_admin)
            )
        if not self._repositorio.buscar_periodo_academico("2026-II"):
            self._repositorio.registrar_periodo_academico(
                PeriodoAcademico("2026-II", date(2026, 9, 7), date(2026, 12, 26))
            )

        tipos = {
            "Código": (".py", ".zip"),
            "Reporte": (".pdf", ".tex", ".zip"),
            "Examen": (".pdf", ".zip"),
        }
        for nombre, extensiones in tipos.items():
            if not self._repositorio.buscar_tipo_recurso(nombre):
                self._repositorio.registrar_tipo_recurso(
                    TipoRecurso(f"TIP-{nombre.upper()}", nombre, extensiones)
                )
        if not self._repositorio.buscar_categoria("Apuntes"):
            self._repositorio.registrar_categoria(
                Categoria("CAT001", "Apuntes", "Material de estudio")
            )

    def registrar_estudiante(self, datos):
        """Valida los datos del formulario, crea el perfil y guarda la cuenta si el registro tiene éxito."""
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
        if not Usuario.correo_es_institucional(correo) or self._repositorio.buscar_usuario(f"EST-{codigo}"):
            return False, "Use un correo @unsch.edu.pe y un código que no esté registrado."

        estudiante = Estudiante(f"EST-{codigo}", codigo, correo, contrasena, int(semestre))
        anterior = capturar_estado(self._repositorio)
        if not self._repositorio.registrar_usuario(estudiante):
            return False, "Use un correo @unsch.edu.pe y un código que no esté registrado."
        Perfil(f"PERF-{codigo}", estudiante, nombres, apellidos)
        if not self._guardar_cambio(anterior):
            return False, MENSAJE_GUARDADO
        return True, f"Registro correcto. Su identificador es {estudiante.usuario_id}."

    def iniciar_sesion(self, usuario_id, contrasena):
        """Autentica la cuenta y genera un token aleatorio que se conserva solo en memoria."""
        usuario = self._repositorio.autenticar_usuario(usuario_id.strip(), contrasena)
        if not usuario:
            return None
        token = secrets.token_urlsafe(24)
        self._sesiones[token] = usuario.usuario_id
        return token

    def cerrar_sesion(self, token):
        """Finaliza la sesión indicada y actualiza el estado de acceso."""
        usuario = self.usuario_por_token(token)
        self._sesiones.pop(token, None)
        if usuario and usuario.usuario_id not in self._sesiones.values():
            usuario.cerrar_sesion()

    def usuario_por_token(self, token):
        """Resuelve el token solo si la cuenta sigue activa y con sesión iniciada."""
        usuario_id = self._sesiones.get(token)
        usuario = self._repositorio.buscar_usuario(usuario_id) if usuario_id else None
        return usuario if usuario and usuario.activo and usuario.sesion_iniciada else None

    def publicar_recurso(self, estudiante, datos, archivo):
        """Valida la sesión y el formulario, guarda el archivo y revierte la operación si falla la persistencia."""
        if (
            not isinstance(estudiante, Estudiante) or not estudiante.sesion_iniciada
            or self._repositorio.buscar_usuario(estudiante.usuario_id) is not estudiante
        ):
            return False, "Debe iniciar sesión como estudiante.", None

        curso = self._repositorio.buscar_curso(datos.get("curso", ""))
        tipo = self._repositorio.buscar_tipo_recurso(datos.get("tipo", ""))
        periodo = self._repositorio.buscar_periodo_academico(datos.get("periodo", ""))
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

        recurso_id = f"REC-{len(self._repositorio.recursos) + 1:03d}"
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

        anterior = capturar_estado(self._repositorio)
        clave = f"{uuid4().hex}{recurso.archivo_adjunto.extension}"
        try:
            ubicacion = self._almacenamiento.guardar_archivo(clave, contenido)
        except ErrorAlmacenamiento as error:
            LOGGER.warning("%s", error)
            return False, "No se pudo guardar el archivo. Vuelva a intentar.", None
        recurso.archivo_adjunto.asignar_ruta(ubicacion)
        if not self._repositorio.publicar_recurso(recurso):
            self._retirar_adjunto(ubicacion)
            return False, "No se pudo publicar este recurso.", None
        categoria = self._repositorio.buscar_categoria(datos.get("categoria", ""))
        if categoria:
            categoria.agregar_recurso(recurso)
        if not self._guardar_cambio(anterior, ubicacion):
            return False, MENSAJE_GUARDADO, None
        return True, "Recurso publicado correctamente.", recurso

    def descargar_recurso(self, usuario, recurso_id):
        """Exige acceso válido y recurso visible antes de leer los bytes del adjunto."""
        if (
            not usuario or not usuario.activo or not usuario.sesion_iniciada
            or self._repositorio.buscar_usuario(usuario.usuario_id) is not usuario
        ):
            raise PermissionError
        recurso = self._repositorio.buscar_recurso(recurso_id)
        if not recurso or not recurso.visible:
            raise PermissionError
        ubicacion = recurso.archivo_adjunto.ruta_archivo
        if not ubicacion:
            raise FileNotFoundError
        return recurso.nombre_archivo, self._almacenamiento.leer_archivo(ubicacion)

    def moderar_recurso(self, administrador, recurso_id, motivo):
        """Busca el material, aplica la moderación y guarda el resultado o revierte el cambio."""
        if (
            not isinstance(administrador, Administrador)
            or self._repositorio.buscar_usuario(administrador.usuario_id) is not administrador
        ):
            return False, "No tiene autorización para moderar."
        recurso = self._repositorio.buscar_recurso(recurso_id)
        if not recurso or not recurso.visible:
            return False, "No se encontró un recurso visible con ese identificador."
        accion = AccionModeracion(
            f"MOD-{len(self._repositorio.acciones_moderacion) + 1:03d}",
            administrador,
            recurso,
            motivo,
        )
        anterior = capturar_estado(self._repositorio)
        if self._repositorio.registrar_accion_moderacion(accion):
            if not self._guardar_cambio(anterior):
                return False, MENSAJE_GUARDADO
            return True, "Recurso ocultado y autor notificado."
        return False, "No se pudo moderar el recurso."

    def registrar_categoria(self, datos):
        """Valida la categoría y guarda el cambio; si falla el guardado, restaura el estado anterior."""
        nombre = datos.get("nombre", "").strip()
        descripcion = datos.get("descripcion", "").strip()
        categoria = Categoria(f"CAT-{len(self._repositorio.categorias) + 1:03d}", nombre, descripcion)
        anterior = capturar_estado(self._repositorio)
        if self._repositorio.registrar_categoria(categoria):
            if not self._guardar_cambio(anterior):
                return False, MENSAJE_GUARDADO
            return True, "Categoría registrada correctamente."
        return False, "La categoría no es válida o ya existe."


    @property
    def repositorio(self):
        """Consulta repositorio sin permitir su reemplazo directo."""
        return self._repositorio

    @property
    def sesiones(self):
        """Consulta sesiones sin permitir su reemplazo directo."""
        return dict(self._sesiones)

    @property
    def bloqueo(self):
        """Consulta bloqueo sin permitir su reemplazo directo."""
        return self._bloqueo

    @property
    def almacenamiento(self):
        """Consulta almacenamiento sin permitir su reemplazo directo."""
        return self._almacenamiento

    @property
    def mostrar_clave_demo(self):
        """Consulta mostrar clave demo sin permitir su reemplazo directo."""
        return self._mostrar_clave_demo
