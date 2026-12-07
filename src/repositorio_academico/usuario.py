"""Clases de usuario del sistema."""

import hashlib
import hmac
import os
import re


class Usuario:
    """Clase base para todas las personas que acceden al repositorio."""

    DOMINIO_INSTITUCIONAL = "@unsch.edu.pe"

    def __init__(self, usuario_id, nombre_completo, correo, contrasena, *, contrasena_hash=None):
        """Prepara el estado inicial de Usuario y conserva sus datos dentro del objeto."""
        self._usuario_id = usuario_id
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
        # La sal hace que dos cuentas con la misma clave tengan hashes distintos.
        sal = os.urandom(16)
        resumen = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, 200_000)
        return f"{sal.hex()}${resumen.hex()}"

    @staticmethod
    def _verificar_contrasena(contrasena, contrasena_hash):
        """Compara el hash calculado con el guardado y rechaza formatos inválidos."""
        if not isinstance(contrasena, str) or not isinstance(contrasena_hash, str):
            return False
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
        """Consulta el valor sin modificar el estado del objeto."""
        return self._correo

    @property
    def activo(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._activo

    @property
    def sesion_iniciada(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._sesion_iniciada

    @property
    def notificaciones(self):
        """Devuelve una tupla para consultar la colección sin modificar la lista interna."""
        return tuple(self._notificaciones)

    def tiene_correo_institucional(self):
        """Consulta si el correo de esta cuenta pertenece al dominio institucional."""
        return self.correo_es_institucional(self._correo)

    @classmethod
    def correo_es_institucional(cls, correo):
        """Valida la estructura del correo y el dominio de la universidad."""
        if not isinstance(correo, str):
            return False
        return re.fullmatch(r"[^@\s]+" + re.escape(cls.DOMINIO_INSTITUCIONAL), correo.strip().lower()) is not None

    def autenticar(self, contrasena):
        """Comprueba la clave sin exponer su valor original."""
        if not self._activo or not self._verificar_contrasena(contrasena, self.__contrasena_hash):
            return False
        self._sesion_iniciada = True
        return True

    def cerrar_sesion(self):
        """Finaliza la sesión indicada y actualiza el estado de acceso."""
        self._sesion_iniciada = False

    def solicitar_restablecimiento(self):
        """Representa la solicitud; el envío de correo se implementará después."""
        if not self._activo:
            return False
        self.cerrar_sesion()
        return True

    def bloquear(self):
        """Desactiva la cuenta y cierra su sesión."""
        self._activo = False
        self.cerrar_sesion()

    def recibir_notificacion(self, mensaje):
        """Guarda el mensaje en la colección interna de avisos del usuario."""
        self._notificaciones.append(mensaje)

    def obtener_rol(self):
        """Informa el rol del objeto; las subclases ofrecen su propia respuesta."""
        return "Usuario"

    def datos_de_acceso(self):
        """Entrega al almacenamiento el hash y el estado durable de la cuenta."""
        return {
            "id": self._usuario_id,
            "nombre": self.nombre_completo,
            "correo": self.correo,
            "hash": self.__contrasena_hash,
            "activo": self.activo,
            "notificaciones": self.notificaciones,
            "rol": self.obtener_rol(),
        }

    def recuperar_acceso(self, datos, sesion_iniciada=False):
        """Restaura los datos durables de la cuenta y solo recupera sesiones autorizadas por la aplicación."""
        self.nombre_completo = datos["nombre"]
        self._activo = datos["activo"]
        self._notificaciones = list(datos["notificaciones"])
        self._sesion_iniciada = self._activo and sesion_iniciada


    @property
    def usuario_id(self):
        """Consulta usuario id sin permitir su reemplazo directo."""
        return self._usuario_id

    @property
    def nombre_completo(self):
        """Consulta nombre completo."""
        return self._nombre_completo

    @nombre_completo.setter
    def nombre_completo(self, valor):
        """Valida el nuevo valor antes de modificar el dato anterior."""
        if not isinstance(valor, str):
            raise TypeError("El valor debe ser texto.")
        if not valor.strip():
            raise ValueError("El texto no puede quedar vacío.")
        self._nombre_completo = valor.strip()


class Estudiante(Usuario):
    """Usuario que puede publicar recursos académicos."""

    def __init__(self, usuario_id, codigo_estudiante, correo, contrasena, semestre, *, contrasena_hash=None):
        """Prepara el estado inicial de Estudiante y conserva sus datos dentro del objeto."""
        super().__init__(
            usuario_id, f"Estudiante {codigo_estudiante}", correo, contrasena,
            contrasena_hash=contrasena_hash,
        )
        self._codigo_estudiante = codigo_estudiante
        self.semestre = semestre
        self._cursos_aprobados = []
        self._recursos_publicados = []
        self._perfil = None

    @property
    def cursos_aprobados(self):
        """Devuelve una tupla para consultar la colección sin modificar la lista interna."""
        return tuple(self._cursos_aprobados)

    @property
    def recursos_publicados(self):
        """Devuelve una tupla para consultar la colección sin modificar la lista interna."""
        return tuple(self._recursos_publicados)

    @property
    def perfil(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._perfil

    def agregar_curso_aprobado(self, codigo_curso):
        """Incorpora el código del curso aprobado si todavía no está registrado."""
        if codigo_curso not in self._cursos_aprobados:
            self._cursos_aprobados.append(codigo_curso)
            return True
        return False

    def registrar_recurso(self, recurso):
        """Añade una publicación propia sin duplicarla; rechaza recursos de otro autor."""
        if recurso.autor is not self:
            raise ValueError("El recurso pertenece a otro estudiante.")
        if recurso not in self._recursos_publicados:
            self._recursos_publicados.append(recurso)

    def asignar_perfil(self, perfil):
        """Vincula el perfil después de comprobar que pertenece a este estudiante."""
        if perfil.estudiante is not self:
            raise ValueError("El perfil pertenece a otro estudiante.")
        self._perfil = perfil

    def obtener_rol(self):
        """Informa el rol del objeto; las subclases ofrecen su propia respuesta."""
        return "Estudiante"


    @property
    def codigo_estudiante(self):
        """Consulta codigo estudiante sin permitir su reemplazo directo."""
        return self._codigo_estudiante

    @property
    def semestre(self):
        """Consulta semestre."""
        return self._semestre

    @semestre.setter
    def semestre(self, valor):
        """Valida el nuevo valor antes de modificar el dato anterior."""
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
            raise ValueError("El semestre debe ser un entero positivo.")
        self._semestre = valor


class Administrador(Usuario):
    """Usuario responsable de acciones administrativas iniciales."""

    def __init__(self, usuario_id, codigo_administrador, correo, contrasena, *, contrasena_hash=None):
        """Prepara el estado inicial de Administrador y conserva sus datos dentro del objeto."""
        super().__init__(
            usuario_id, f"Administrador {codigo_administrador}", correo, contrasena,
            contrasena_hash=contrasena_hash,
        )
        self._codigo_administrador = codigo_administrador

    def bloquear_usuario(self, usuario):
        """Solicita a la cuenta seleccionada que se desactive y cierre su sesión."""
        usuario.bloquear()

    def obtener_rol(self):
        """Informa el rol del objeto; las subclases ofrecen su propia respuesta."""
        return "Administrador"


    @property
    def codigo_administrador(self):
        """Consulta codigo administrador sin permitir su reemplazo directo."""
        return self._codigo_administrador
