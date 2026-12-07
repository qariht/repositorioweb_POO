"""Acción de moderación aplicada por un administrador."""

from datetime import datetime

from .usuario import Administrador


class AccionModeracion:
    """Registra quién oculta un recurso y por qué lo hace."""
    def __init__(self, accion_id, administrador, recurso, motivo, *, fecha=None, registrada=False):
        """Prepara el estado inicial de AccionModeracion y conserva sus datos dentro del objeto."""
        self._accion_id = accion_id
        self._administrador = administrador
        self._recurso = recurso
        self._motivo = motivo.strip()
        self._fecha = fecha if fecha is not None else datetime.now()
        self._registrada = registrada

    @property
    def registrada(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._registrada

    def registrar(self):
        """Comprueba al administrador, oculta el recurso y notifica al autor una sola vez."""
        if (
            not isinstance(self._administrador, Administrador)
            or not self._administrador.activo
            or not self._administrador.sesion_iniciada
            or not self._motivo
            or self._registrada
        ):
            return False
        self._recurso.ocultar()
        self._recurso.autor.recibir_notificacion(
            f"Tu recurso '{self._recurso.titulo}' fue ocultado. Motivo: {self._motivo}"
        )
        self._registrada = True
        return True


    @property
    def accion_id(self):
        """Consulta accion id sin permitir su reemplazo directo."""
        return self._accion_id

    @property
    def administrador(self):
        """Consulta administrador sin permitir su reemplazo directo."""
        return self._administrador

    @property
    def recurso(self):
        """Consulta recurso sin permitir su reemplazo directo."""
        return self._recurso

    @property
    def motivo(self):
        """Consulta motivo sin permitir su reemplazo directo."""
        return self._motivo

    @property
    def fecha(self):
        """Consulta fecha sin permitir su reemplazo directo."""
        return self._fecha
