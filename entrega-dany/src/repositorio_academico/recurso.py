"""Clase que representa un material publicado en el repositorio."""

from .archivo_adjunto import ArchivoAdjunto


class Recurso:
    EXTENSIONES_PERMITIDAS = ArchivoAdjunto.EXTENSIONES_PERMITIDAS
    TAMANIO_MAXIMO_MB = ArchivoAdjunto.TAMANIO_MAXIMO_MB
    TIPOS_APORTE = ("Código", "Reporte", "Examen")

    def __init__(
        self,
        recurso_id,
        titulo,
        descripcion,
        autor,
        curso,
        tipo_aporte,
        nombre_archivo,
        tamanio_mb,
        periodo_academico=None,
        tipo_recurso=None,
        ruta_archivo=None,
        *,
        publicado=False,
    ):
        self.recurso_id = recurso_id
        self.titulo = titulo
        self.descripcion = descripcion
        self.autor = autor
        self.curso = curso
        self.tipo_aporte = tipo_aporte
        self.archivo_adjunto = ArchivoAdjunto(nombre_archivo, tamanio_mb, ruta_archivo)
        self.periodo_academico = periodo_academico
        self.tipo_recurso = tipo_recurso
        self._categorias = []
        self._publicado = publicado

    @property
    def publicado(self):
        return self._publicado

    @property
    def visible(self):
        return self._publicado

    @property
    def nombre_archivo(self):
        return self.archivo_adjunto.nombre_archivo

    @property
    def tamanio_mb(self):
        return self.archivo_adjunto.tamanio_mb

    @property
    def categorias(self):
        return tuple(self._categorias)

    def tiene_formato_permitido(self):
        if not self.archivo_adjunto.validar_formato():
            return False
        return not self.tipo_recurso or self.tipo_recurso.permite_extension(self.archivo_adjunto.extension)

    def tiene_tamanio_permitido(self):
        return self.archivo_adjunto.validar_tamanio()

    def tiene_tipo_valido(self):
        return self.tipo_aporte in self.TIPOS_APORTE

    def puede_publicarse(self):
        return (
            self.autor.activo
            and self.curso.activo
            and self.tiene_formato_permitido()
            and self.tiene_tamanio_permitido()
            and self.tiene_tipo_valido()
        )

    def publicar(self):
        if self.puede_publicarse():
            self._publicado = True
            return True
        return False

    def ocultar(self):
        self._publicado = False

    def agregar_categoria(self, categoria):
        if categoria not in self._categorias:
            self._categorias.append(categoria)

    def quitar_categoria(self, categoria):
        if categoria in self._categorias:
            self._categorias.remove(categoria)
