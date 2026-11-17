"""Archivo lógico asociado a un recurso académico."""


class ArchivoAdjunto:
    EXTENSIONES_PERMITIDAS = (".py", ".tex", ".pdf", ".zip")
    TAMANIO_MAXIMO_MB = 20

    def __init__(self, nombre_archivo, tamanio_mb, ruta_archivo=None):
        self.nombre_archivo = nombre_archivo.strip()
        self.tamanio_mb = tamanio_mb
        self.ruta_archivo = ruta_archivo

    @property
    def extension(self):
        punto = self.nombre_archivo.rfind(".")
        return self.nombre_archivo[punto:].lower() if punto >= 0 else ""

    def validar_formato(self):
        return self.extension in self.EXTENSIONES_PERMITIDAS

    def validar_tamanio(self):
        return isinstance(self.tamanio_mb, (int, float)) and 0 < self.tamanio_mb <= self.TAMANIO_MAXIMO_MB

    def asignar_ruta(self, ruta_archivo):
        self.ruta_archivo = ruta_archivo
