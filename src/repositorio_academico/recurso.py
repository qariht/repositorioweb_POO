"""Clase que representa un material publicado en el repositorio."""

from .archivo_adjunto import ArchivoAdjunto


class Recurso:
    """Representa un material académico y compone su archivo adjunto."""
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
        """Prepara el estado inicial de Recurso y conserva sus datos dentro del objeto."""
        self._recurso_id = recurso_id
        self._titulo = titulo
        self._descripcion = descripcion
        self._autor = autor
        self._curso = curso
        self._tipo_aporte = tipo_aporte
        # El recurso delega las reglas del archivo al objeto que lo representa.
        self._archivo_adjunto = ArchivoAdjunto(nombre_archivo, tamanio_mb, ruta_archivo)
        self._periodo_academico = periodo_academico
        self._tipo_recurso = tipo_recurso
        self._categorias = []
        self._publicado = publicado

    @property
    def publicado(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._publicado

    @property
    def visible(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._publicado

    @property
    def nombre_archivo(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._archivo_adjunto.nombre_archivo

    @property
    def tamanio_mb(self):
        """Consulta el valor sin modificar el estado del objeto."""
        return self._archivo_adjunto.tamanio_mb

    @property
    def categorias(self):
        """Devuelve una tupla para consultar la colección sin modificar la lista interna."""
        return tuple(self._categorias)

    def tiene_formato_permitido(self):
        """Comprueba tanto los formatos generales como los del tipo de recurso elegido."""
        if not self._archivo_adjunto.validar_formato():
            return False
        return not self._tipo_recurso or self._tipo_recurso.permite_extension(self._archivo_adjunto.extension)

    def tiene_tamanio_permitido(self):
        """Delega la comprobación del tamaño al archivo adjunto."""
        return self._archivo_adjunto.validar_tamanio()

    def tiene_tipo_valido(self):
        """Comprueba que el aporte sea Código, Reporte o Examen."""
        return self._tipo_aporte in self.TIPOS_APORTE

    def puede_publicarse(self):
        """Reúne las condiciones del autor, curso, formato, tamaño y tipo antes de publicar."""
        return (
            self._autor.activo
            and self._curso.activo
            and self.tiene_formato_permitido()
            and self.tiene_tamanio_permitido()
            and self.tiene_tipo_valido()
        )

    def publicar(self):
        """Cambia el recurso a publicado únicamente cuando cumple las reglas del dominio."""
        if self.puede_publicarse():
            self._publicado = True
            return True
        return False

    def ocultar(self):
        """Retira el recurso de los resultados públicos sin borrar el archivo ni su historial."""
        self._publicado = False

    def agregar_categoria(self, categoria):
        """Añade la categoría si todavía no aparece en el recurso."""
        if categoria not in self._categorias:
            self._categorias.append(categoria)

    def quitar_categoria(self, categoria):
        """Retira la categoría del recurso si la relación existe."""
        if categoria in self._categorias:
            self._categorias.remove(categoria)


    @property
    def recurso_id(self):
        """Consulta recurso id sin permitir su reemplazo directo."""
        return self._recurso_id

    @property
    def titulo(self):
        """Consulta titulo sin permitir su reemplazo directo."""
        return self._titulo

    @property
    def descripcion(self):
        """Consulta descripcion sin permitir su reemplazo directo."""
        return self._descripcion

    @property
    def autor(self):
        """Consulta autor sin permitir su reemplazo directo."""
        return self._autor

    @property
    def curso(self):
        """Consulta curso sin permitir su reemplazo directo."""
        return self._curso

    @property
    def tipo_aporte(self):
        """Consulta tipo aporte sin permitir su reemplazo directo."""
        return self._tipo_aporte

    @property
    def archivo_adjunto(self):
        """Consulta archivo adjunto sin permitir su reemplazo directo."""
        return self._archivo_adjunto

    @property
    def periodo_academico(self):
        """Consulta periodo academico sin permitir su reemplazo directo."""
        return self._periodo_academico

    @property
    def tipo_recurso(self):
        """Consulta tipo recurso sin permitir su reemplazo directo."""
        return self._tipo_recurso
