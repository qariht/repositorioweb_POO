"""Clasificación de un recurso y sus extensiones permitidas."""


class TipoRecurso:
    def __init__(self, tipo_id, nombre, extensiones_permitidas):
        self.tipo_id = tipo_id
        self.nombre = nombre.strip()
        self.extensiones_permitidas = tuple(
            extension.lower() if extension.startswith(".") else f".{extension.lower()}"
            for extension in extensiones_permitidas
        )

    def permite_extension(self, extension):
        extension = extension.lower()
        if not extension.startswith("."):
            extension = f".{extension}"
        return extension in self.extensiones_permitidas
