"""Clase coordinadora del avance inicial."""

from .usuario import Estudiante


class RepositorioAcademico:
    """Coordina los registros, las búsquedas y las reglas compartidas."""
    def __init__(self, nombre):
        """Prepara el estado inicial de RepositorioAcademico y conserva sus datos dentro del objeto."""
        self._nombre = nombre
        self._usuarios = {}
        self._cursos = {}
        self._recursos = {}
        self._periodos_academicos = {}
        self._tipos_recurso = {}
        self._categorias = {}
        self._acciones_moderacion = []

    @property
    def usuarios(self):
        """Devuelve los usuarios en orden de registro."""
        return tuple(self._usuarios.values())

    @property
    def cursos(self):
        """Devuelve los cursos en orden de registro."""
        return tuple(self._cursos.values())

    @property
    def recursos(self):
        """Devuelve los recursos en orden de registro."""
        return tuple(self._recursos.values())

    @property
    def periodos_academicos(self):
        """Devuelve los periodos en orden de registro."""
        return tuple(self._periodos_academicos.values())

    @property
    def tipos_recurso(self):
        """Devuelve los tipos de recurso en orden de registro."""
        return tuple(self._tipos_recurso.values())

    @property
    def categorias(self):
        """Devuelve las categorías en orden de registro."""
        return tuple(self._categorias.values())

    @property
    def acciones_moderacion(self):
        """Devuelve una tupla para consultar la colección sin modificar la lista interna."""
        return tuple(self._acciones_moderacion)

    def registrar_usuario(self, usuario):
        """Admite la cuenta si usa correo institucional y su identificador no está repetido."""
        if not usuario.tiene_correo_institucional() or self.buscar_usuario(usuario.usuario_id):
            return False
        self._usuarios[usuario.usuario_id] = usuario
        return True

    def buscar_usuario(self, usuario_id):
        """Busca por identificador y devuelve None cuando no encuentra la cuenta."""
        return self._usuarios.get(usuario_id)

    def autenticar_usuario(self, usuario_id, contrasena):
        """Devuelve el usuario autenticado o ``None`` cuando los datos no son válidos."""
        usuario = self.buscar_usuario(usuario_id)

        if usuario and usuario.autenticar(contrasena):
            return usuario
        return None

    def registrar_curso(self, curso):
        """Registra el curso si su código todavía no existe."""
        if self.buscar_curso(curso.codigo):
            return False
        self._cursos[curso.codigo] = curso
        return True

    def buscar_curso(self, codigo_curso):
        """Busca un curso por código, sin distinguir mayúsculas de minúsculas."""
        return self._cursos.get(codigo_curso.upper())

    def registrar_periodo_academico(self, periodo):
        """Registra un periodo con fechas coherentes y código no repetido."""
        if not periodo.es_valido() or self.buscar_periodo_academico(periodo.codigo):
            return False
        self._periodos_academicos[periodo.codigo] = periodo
        return True

    def buscar_periodo_academico(self, codigo):
        """Busca el periodo por su código normalizado."""
        return self._periodos_academicos.get(codigo.upper())

    def registrar_tipo_recurso(self, tipo_recurso):
        """Registra un tipo con nombre y evita repetir el nombre de otro tipo."""
        if not tipo_recurso.nombre or self.buscar_tipo_recurso(tipo_recurso.nombre):
            return False
        self._tipos_recurso[tipo_recurso.nombre.lower()] = tipo_recurso
        return True

    def buscar_tipo_recurso(self, nombre):
        """Busca el tipo por nombre, sin distinguir mayúsculas de minúsculas."""
        return self._tipos_recurso.get(nombre.lower())

    def registrar_categoria(self, categoria):
        """Registra una categoría con nombre no vacío y no repetido."""
        if not categoria.nombre or self.buscar_categoria(categoria.nombre):
            return False
        self._categorias[categoria.nombre.lower()] = categoria
        return True

    def buscar_categoria(self, nombre):
        """Busca la categoría por nombre, sin distinguir mayúsculas de minúsculas."""
        return self._categorias.get(nombre.lower())

    def publicar_recurso(self, recurso):
        """Publica solo recursos de estudiantes registrados y cursos existentes."""
        autor_registrado = self.buscar_usuario(recurso.autor.usuario_id) is recurso.autor
        curso_registrado = self.buscar_curso(recurso.curso.codigo) is recurso.curso

        if not isinstance(recurso.autor, Estudiante) or not autor_registrado or not curso_registrado:
            return False

        # El mismo identificador no puede representar dos publicaciones.
        if self.buscar_recurso(recurso.recurso_id) is not None:
            return False
        if recurso.publicar():
            self._incorporar_recurso(recurso)
            return True
        return False

    def buscar_recurso(self, recurso_id):
        """Devuelve el recurso por su identificador, incluso si está oculto."""
        return self._recursos.get(recurso_id)

    def buscar_recursos(self, texto="", codigo_curso=None):
        """Devuelve los recursos publicados que coinciden con el texto y el curso."""
        texto = texto.lower().strip()
        resultados = []

        if codigo_curso is not None:
            codigo_curso = codigo_curso.upper()
        for recurso in self._recursos.values():
            coincide_texto = texto in recurso.titulo.lower() or texto in recurso.descripcion.lower()
            coincide_curso = codigo_curso is None or recurso.curso.codigo == codigo_curso

            if recurso.publicado and coincide_texto and coincide_curso:
                resultados.append(recurso)

        return resultados

    def filtrar_recursos(self, filtro):
        """Delega la búsqueda combinada al objeto que contiene los criterios."""
        return filtro.aplicar(self._recursos.values())

    def registrar_accion_moderacion(self, accion):
        """Añade la acción al historial únicamente cuando la moderación se realiza."""
        if accion.registrar():
            self._acciones_moderacion.append(accion)
            return True
        return False

    def cargar_historial(self, recursos, acciones):
        """Incorpora registros restaurados a un repositorio recién construido."""
        recursos = tuple(recursos)
        identificadores = {recurso.recurso_id for recurso in recursos}
        if len(identificadores) != len(recursos) or identificadores.intersection(self._recursos):
            raise ValueError("El historial contiene identificadores de recursos repetidos.")
        for recurso in recursos:
            self._incorporar_recurso(recurso)
        self._acciones_moderacion.extend(acciones)

    def _incorporar_recurso(self, recurso):
        """Añade el recurso al repositorio y a las publicaciones de su autor."""
        recurso.autor.registrar_recurso(recurso)
        self._recursos[recurso.recurso_id] = recurso


    @property
    def nombre(self):
        """Consulta nombre sin permitir su reemplazo directo."""
        return self._nombre
