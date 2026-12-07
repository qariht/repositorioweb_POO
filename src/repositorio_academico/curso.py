"""Clase que representa un curso de la malla curricular."""


class Curso:
    """Representa un curso y controla si admite nuevas publicaciones."""
    def __init__(self, codigo, nombre, activo=True):
        """Prepara el estado inicial de Curso y conserva sus datos dentro del objeto."""
        self._codigo = codigo.upper()
        self._nombre = nombre
        self._activo = activo

    def desactivar(self):
        """Desactiva el curso para impedir nuevas publicaciones asociadas a él."""
        self._activo = False

    def __str__(self):
        """Presenta el código y el nombre del curso en una sola línea."""
        return f"{self._codigo} - {self._nombre}"


    @property
    def codigo(self):
        """Consulta codigo sin permitir su reemplazo directo."""
        return self._codigo

    @property
    def nombre(self):
        """Consulta nombre sin permitir su reemplazo directo."""
        return self._nombre

    @property
    def activo(self):
        """Consulta activo sin permitir su reemplazo directo."""
        return self._activo
