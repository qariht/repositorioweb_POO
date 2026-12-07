"""Clasificación de un recurso y sus extensiones permitidas."""


class TipoRecurso:
    """Relaciona cada tipo de material con sus extensiones permitidas."""
    def __init__(self, tipo_id, nombre, extensiones_permitidas):
        """Prepara el estado inicial de TipoRecurso y conserva sus datos dentro del objeto."""
        self._tipo_id = tipo_id
        self._nombre = nombre.strip()
        self._extensiones_permitidas = tuple(
            extension.lower() if extension.startswith(".") else f".{extension.lower()}"
            for extension in extensiones_permitidas
        )

    def permite_extension(self, extension):
        """Normaliza la extensión y la compara con los formatos de este tipo de material."""
        extension = extension.lower()
        if not extension.startswith("."):
            extension = f".{extension}"
        return extension in self._extensiones_permitidas


    @property
    def tipo_id(self):
        """Consulta tipo id sin permitir su reemplazo directo."""
        return self._tipo_id

    @property
    def nombre(self):
        """Consulta nombre sin permitir su reemplazo directo."""
        return self._nombre

    @property
    def extensiones_permitidas(self):
        """Consulta extensiones permitidas sin permitir su reemplazo directo."""
        return self._extensiones_permitidas
