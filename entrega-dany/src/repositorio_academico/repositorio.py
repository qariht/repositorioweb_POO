"""Clase coordinadora del avance inicial."""

from .usuario import Estudiante


class RepositorioAcademico:
    def __init__(self, nombre):
        self.nombre = nombre
        self._usuarios = []
        self._cursos = []
        self._recursos = []
        self._periodos_academicos = []
        self._tipos_recurso = []
        self._categorias = []
        self._acciones_moderacion = []

    @property
    def usuarios(self):
        return tuple(self._usuarios)

    @property
    def cursos(self):
        return tuple(self._cursos)

    @property
    def recursos(self):
        return tuple(self._recursos)

    @property
    def periodos_academicos(self):
        return tuple(self._periodos_academicos)

    @property
    def tipos_recurso(self):
        return tuple(self._tipos_recurso)

    @property
    def categorias(self):
        return tuple(self._categorias)

    @property
    def acciones_moderacion(self):
        return tuple(self._acciones_moderacion)

    def registrar_usuario(self, usuario):
        if not usuario.tiene_correo_institucional() or self.buscar_usuario(usuario.usuario_id):
            return False
        self._usuarios.append(usuario)
        return True

    def buscar_usuario(self, usuario_id):
        for usuario in self._usuarios:
            if usuario.usuario_id == usuario_id:
                return usuario
        return None

    def autenticar_usuario(self, usuario_id, contrasena):
        """Devuelve el usuario autenticado o ``None`` cuando los datos no son válidos."""
        usuario = self.buscar_usuario(usuario_id)

        if usuario and usuario.autenticar(contrasena):
            return usuario
        return None

    def registrar_curso(self, curso):
        if self.buscar_curso(curso.codigo):
            return False
        self._cursos.append(curso)
        return True

    def buscar_curso(self, codigo_curso):
        for curso in self._cursos:
            if curso.codigo == codigo_curso.upper():
                return curso
        return None

    def registrar_periodo_academico(self, periodo):
        if not periodo.es_valido() or self.buscar_periodo_academico(periodo.codigo):
            return False
        self._periodos_academicos.append(periodo)
        return True

    def buscar_periodo_academico(self, codigo):
        for periodo in self._periodos_academicos:
            if periodo.codigo == codigo.upper():
                return periodo
        return None

    def registrar_tipo_recurso(self, tipo_recurso):
        if not tipo_recurso.nombre or self.buscar_tipo_recurso(tipo_recurso.nombre):
            return False
        self._tipos_recurso.append(tipo_recurso)
        return True

    def buscar_tipo_recurso(self, nombre):
        for tipo_recurso in self._tipos_recurso:
            if tipo_recurso.nombre.lower() == nombre.lower():
                return tipo_recurso
        return None

    def registrar_categoria(self, categoria):
        if not categoria.nombre or self.buscar_categoria(categoria.nombre):
            return False
        self._categorias.append(categoria)
        return True

    def buscar_categoria(self, nombre):
        for categoria in self._categorias:
            if categoria.nombre.lower() == nombre.lower():
                return categoria
        return None

    def publicar_recurso(self, recurso):
        """Publica solo recursos de estudiantes registrados y cursos existentes."""
        autor_registrado = self.buscar_usuario(recurso.autor.usuario_id) is recurso.autor
        curso_registrado = self.buscar_curso(recurso.curso.codigo) is recurso.curso

        if not isinstance(recurso.autor, Estudiante) or not autor_registrado or not curso_registrado:
            return False

        if recurso.publicar():
            self._incorporar_recurso(recurso)
            return True
        return False

    def buscar_recursos(self, texto="", codigo_curso=None):
        texto = texto.lower().strip()
        resultados = []

        for recurso in self._recursos:
            coincide_texto = texto in recurso.titulo.lower() or texto in recurso.descripcion.lower()
            coincide_curso = codigo_curso is None or recurso.curso.codigo == codigo_curso.upper()

            if recurso.publicado and coincide_texto and coincide_curso:
                resultados.append(recurso)

        return resultados

    def filtrar_recursos(self, filtro):
        return filtro.aplicar(self._recursos)

    def registrar_accion_moderacion(self, accion):
        if accion.registrar():
            self._acciones_moderacion.append(accion)
            return True
        return False

    def cargar_historial(self, recursos, acciones):
        """Incorpora registros restaurados a un repositorio recién construido."""
        for recurso in recursos:
            self._incorporar_recurso(recurso)
        self._acciones_moderacion.extend(acciones)

    def _incorporar_recurso(self, recurso):
        self._recursos.append(recurso)
        recurso.autor.registrar_recurso(recurso)
