"""Acción de moderación aplicada por un administrador."""

from datetime import datetime

from .usuario import Administrador


class AccionModeracion:
    def __init__(self, accion_id, administrador, recurso, motivo, *, fecha=None, registrada=False):
        self.accion_id = accion_id
        self.administrador = administrador
        self.recurso = recurso
        self.motivo = motivo.strip()
        self.fecha = fecha if fecha is not None else datetime.now()
        self._registrada = registrada

    @property
    def registrada(self):
        return self._registrada

    def registrar(self):
        if (
            not isinstance(self.administrador, Administrador)
            or not self.administrador.activo
            or not self.administrador.sesion_iniciada
            or not self.motivo
            or self._registrada
        ):
            return False
        self.recurso.ocultar()
        self.recurso.autor.recibir_notificacion(
            f"Tu recurso '{self.recurso.titulo}' fue ocultado. Motivo: {self.motivo}"
        )
        self._registrada = True
        return True
