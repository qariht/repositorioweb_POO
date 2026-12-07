"""Archivo lógico asociado a un recurso académico."""


class ArchivoAdjunto:
    """Conserva los datos del archivo y comprueba su formato y tamaño."""
    EXTENSIONES_PERMITIDAS = (".py", ".tex", ".pdf", ".zip")
    TAMANIO_MAXIMO_MB = 20

    def __init__(self, nombre_archivo, tamanio_mb, ruta_archivo=None):
        """Prepara el estado inicial de ArchivoAdjunto y conserva sus datos dentro del objeto."""
        self._nombre_archivo = nombre_archivo.strip()
        self._tamanio_mb = tamanio_mb
        self._ruta_archivo = ruta_archivo

    @property
    def extension(self):
        """Consulta el valor sin modificar el estado del objeto."""
        punto = self._nombre_archivo.rfind(".")
        return self._nombre_archivo[punto:].lower() if punto >= 0 else ""

    def validar_formato(self):
        """Comprueba la extensión del nombre; no inspecciona el contenido del archivo."""
        return self.extension in self.EXTENSIONES_PERMITIDAS

    def validar_tamanio(self):
        """Acepta tamaños mayores que cero y de hasta 20 MB; un booleano no representa un tamaño."""
        return not isinstance(self._tamanio_mb, bool) and isinstance(self._tamanio_mb, (int, float)) and 0 < self._tamanio_mb <= self.TAMANIO_MAXIMO_MB

    def asignar_ruta(self, ruta_archivo):
        """Registra dónde se guardó el adjunto después de completar la escritura."""
        self._ruta_archivo = ruta_archivo


    @property
    def nombre_archivo(self):
        """Consulta nombre archivo sin permitir su reemplazo directo."""
        return self._nombre_archivo

    @property
    def tamanio_mb(self):
        """Consulta tamanio mb sin permitir su reemplazo directo."""
        return self._tamanio_mb

    @property
    def ruta_archivo(self):
        """Consulta ruta archivo sin permitir su reemplazo directo."""
        return self._ruta_archivo
