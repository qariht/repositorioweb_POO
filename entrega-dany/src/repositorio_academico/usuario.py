"""Clases de usuario del sistema."""

import hashlib
import hmac
import os
import re


class Usuario:
    """Clase base para todas las personas que acceden al repositorio."""

    DOMINIO_INSTITUCIONAL = "@unsch.edu.pe"

    def __init__(self, usuario_id, nombre_completo, correo, contrasena, *, contrasena_hash=None):
        self.usuario_id = usuario_id
        self.nombre_completo = nombre_completo
        self._correo = correo.strip().lower()
        self.__contrasena_hash = (
            self._generar_hash(contrasena) if contrasena_hash is None else contrasena_hash
        )
        self._activo = True
        self._sesion_iniciada = False
        self._notificaciones = []

    @staticmethod
    def _generar_hash(contrasena):
        """Genera un hash con sal; la contraseña nunca se guarda como texto."""
        sal = os.urandom(16)
        resumen = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, 200_000)
        return f"{sal.hex()}${resumen.hex()}"

    @staticmethod
    def _verificar_contrasena(contrasena, contrasena_hash):
        try:
            sal_hex, resumen_hex = contrasena_hash.split("$")
            resumen = hashlib.pbkdf2_hmac(
                "sha256", contrasena.encode("utf-8"), bytes.fromhex(sal_hex), 200_000
            )
            return hmac.compare_digest(resumen, bytes.fromhex(resumen_hex))
        except (TypeError, ValueError):
            return False

    @property
    def correo(self):
        return self._correo

    @property
    def activo(self):
        return self._activo

    @property
    def sesion_iniciada(self):
        return self._sesion_iniciada

    @property
    def notificaciones(self):
        return tuple(self._notificaciones)

    def tiene_correo_institucional(self):
        return self.correo_es_institucional(self._correo)

    @classmethod
    def correo_es_institucional(cls, correo):
        return re.fullmatch(r"[^@\s]+" + re.escape(cls.DOMINIO_INSTITUCIONAL), correo.strip().lower()) is not None

    def autenticar(self, contrasena):
        """Comprueba la clave sin exponer su valor original."""
        if not self._activo or not self._verificar_contrasena(contrasena, self.__contrasena_hash):
            return False
        self._sesion_iniciada = True
        return True

    def cerrar_sesion(self):
        self._sesion_iniciada = False

    def solicitar_restablecimiento(self):
        """Representa la solicitud; el envío de correo se implementará después."""
        if not self._activo:
            return False
        self.cerrar_sesion()
        return True

    def bloquear(self):
        self._activo = False
        self.cerrar_sesion()

    def recibir_notificacion(self, mensaje):
        self._notificaciones.append(mensaje)

    def obtener_rol(self):
        return "Usuario"

    def datos_de_acceso(self):
        """Entrega al almacenamiento el hash y el estado durable de la cuenta."""
        return {
            "id": self.usuario_id,
            "nombre": self.nombre_completo,
            "correo": self.correo,
            "hash": self.__contrasena_hash,
            "activo": self.activo,
            "notificaciones": self.notificaciones,
            "rol": self.obtener_rol(),
        }

    def recuperar_acceso(self, datos, sesion_iniciada=False):
        self.nombre_completo = datos["nombre"]
        self._activo = datos["activo"]
        self._notificaciones = list(datos["notificaciones"])
        self._sesion_iniciada = self._activo and sesion_iniciada


class Estudiante(Usuario):
    """Usuario que puede publicar recursos académicos."""

    def __init__(self, usuario_id, codigo_estudiante, correo, contrasena, semestre, *, contrasena_hash=None):
        super().__init__(
            usuario_id, f"Estudiante {codigo_estudiante}", correo, contrasena,
            contrasena_hash=contrasena_hash,
        )
        self.codigo_estudiante = codigo_estudiante
        self.semestre = semestre
        self._cursos_aprobados = []
        self._recursos_publicados = []
        self._perfil = None

    @property
    def cursos_aprobados(self):
        return tuple(self._cursos_aprobados)

    @property
    def recursos_publicados(self):
        return tuple(self._recursos_publicados)

    @property
    def perfil(self):
        return self._perfil

    def agregar_curso_aprobado(self, codigo_curso):
        if codigo_curso not in self._cursos_aprobados:
            self._cursos_aprobados.append(codigo_curso)
            return True
        return False

    def registrar_recurso(self, recurso):
        self._recursos_publicados.append(recurso)

    def asignar_perfil(self, perfil):
        self._perfil = perfil

    def obtener_rol(self):
        return "Estudiante"


class Administrador(Usuario):
    """Usuario responsable de acciones administrativas iniciales."""

    def __init__(self, usuario_id, codigo_administrador, correo, contrasena, *, contrasena_hash=None):
        super().__init__(
            usuario_id, f"Administrador {codigo_administrador}", correo, contrasena,
            contrasena_hash=contrasena_hash,
        )
        self.codigo_administrador = codigo_administrador

    def bloquear_usuario(self, usuario):
        usuario.bloquear()

    def obtener_rol(self):
        return "Administrador"
