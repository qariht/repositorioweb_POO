"""Interfaz de consola para demostrar el modelo orientado a objetos."""

from datetime import date

from .accion_moderacion import AccionModeracion
from .categoria import Categoria
from .curso import Curso
from .filtro_busqueda import FiltroBusqueda
from .periodo_academico import PeriodoAcademico
from .recurso import Recurso
from .tipo_recurso import TipoRecurso
from .usuario import Administrador, Estudiante


class AplicacionConsola:
    """Coordina las opciones del menú sin mezclarlo con las clases del dominio."""

    def __init__(self, repositorio, entrada=input, salida=print):
        """Prepara el estado inicial de AplicacionConsola y conserva sus datos dentro del objeto."""
        self._repositorio = repositorio
        self._entrada = entrada
        self._salida = salida

    def cargar_datos_iniciales(self):
        """Añade datos mínimos para que el proyecto pueda demostrarse al ejecutarlo."""
        if not self._repositorio.buscar_curso("IS-282"):
            self._repositorio.registrar_curso(Curso("IS-282", "Programación Orientada a Objetos"))

        if not self._repositorio.buscar_usuario("ADM001"):
            administrador = Administrador(
                "ADM001",
                "ADM001",
                "admin@unsch.edu.pe",
                "clave-admin",
            )
            self._repositorio.registrar_usuario(administrador)

        if not self._repositorio.buscar_periodo_academico("2026-II"):
            self._repositorio.registrar_periodo_academico(
                PeriodoAcademico("2026-II", date(2026, 9, 7), date(2026, 12, 26))
            )

        tipos_iniciales = {
            "Código": (".py", ".zip"),
            "Reporte": (".pdf", ".tex", ".zip"),
            "Examen": (".pdf", ".zip"),
        }
        for nombre, extensiones in tipos_iniciales.items():
            if not self._repositorio.buscar_tipo_recurso(nombre):
                self._repositorio.registrar_tipo_recurso(TipoRecurso(nombre.upper(), nombre, extensiones))

        if not self._repositorio.buscar_categoria("Apuntes"):
            self._repositorio.registrar_categoria(Categoria("CAT001", "Apuntes", "Material de estudio"))

    def iniciar(self):
        """Mantiene el menú principal de consola hasta que se elige salir."""
        self.cargar_datos_iniciales()
        self._salida(f"\n=== {self._repositorio.nombre} ===")
        self._salida("Avance 3: organización académica y moderación.")

        opcion = ""
        while opcion != "4":
            self._mostrar_menu_principal()
            opcion = self._entrada("Seleccione una opción: ").strip()

            if opcion == "1":
                self.registrar_estudiante()
            elif opcion == "2":
                self.iniciar_sesion()
            elif opcion == "3":
                self.mostrar_recursos(tuple(recurso for recurso in self._repositorio.recursos if recurso.visible))
            elif opcion == "4":
                self._salida("Gracias por usar el repositorio académico.")
            else:
                self._salida("Opción no válida.")

    def _mostrar_menu_principal(self):
        """Presenta las opciones disponibles antes de iniciar sesión."""
        self._salida("\n1. Registrar estudiante")
        self._salida("2. Iniciar sesión")
        self._salida("3. Ver recursos publicados")
        self._salida("4. Salir")

    def registrar_estudiante(self):
        """Lee los datos de consola y comunica si el repositorio admite la nueva cuenta."""
        self._salida("\n--- Registro de estudiante ---")
        codigo = self._entrada("Código de estudiante: ").strip()
        correo = self._entrada("Correo institucional: ").strip()
        contrasena = self._entrada("Contraseña: ").strip()
        semestre = self._leer_entero("Semestre actual: ")

        if not codigo or not contrasena or semestre is None:
            self._salida("Registro cancelado: complete los datos correctamente.")
            return

        estudiante = Estudiante(f"EST-{codigo}", codigo, correo, contrasena, semestre)
        if self._repositorio.registrar_usuario(estudiante):
            self._salida("Estudiante registrado correctamente.")
            self._salida(f"Su identificador de inicio de sesión es: {estudiante.usuario_id}")
        else:
            self._salida("No se pudo registrar. Use correo @unsch.edu.pe y un código no registrado.")

    def iniciar_sesion(self):
        """Pide las credenciales y abre el menú correspondiente al rol autenticado."""
        self._salida("\n--- Inicio de sesión ---")
        usuario_id = self._entrada("Identificador de usuario: ").strip()
        contrasena = self._entrada("Contraseña: ").strip()
        usuario = self._repositorio.autenticar_usuario(usuario_id, contrasena)

        if not usuario:
            self._salida("Credenciales inválidas o usuario bloqueado.")
            return

        self._salida(f"Bienvenido/a, {usuario.nombre_completo}. Rol: {usuario.obtener_rol()}")
        if isinstance(usuario, Estudiante):
            self.menu_estudiante(usuario)
        elif isinstance(usuario, Administrador):
            self.menu_administrador(usuario)

    def menu_estudiante(self, estudiante):
        """Mantiene las opciones de publicación y búsqueda mientras dura la sesión del estudiante."""
        opcion = ""
        while opcion != "4":
            self._salida("\n--- Menú de estudiante ---")
            self._salida("1. Publicar recurso")
            self._salida("2. Buscar recursos")
            self._salida("3. Ver mis recursos")
            self._salida("4. Cerrar sesión")
            opcion = self._entrada("Seleccione una opción: ").strip()

            if opcion == "1":
                self.publicar_recurso(estudiante)
            elif opcion == "2":
                self.buscar_recursos()
            elif opcion == "3":
                self.mostrar_recursos(estudiante.recursos_publicados)
            elif opcion != "4":
                self._salida("Opción no válida.")

        estudiante.cerrar_sesion()

    def menu_administrador(self, administrador):
        """Presenta las operaciones administrativas mientras dura la sesión del administrador."""
        opcion = ""
        while opcion != "7":
            self._salida("\n--- Menú de administrador ---")
            self._salida("1. Registrar curso")
            self._salida("2. Ver usuarios")
            self._salida("3. Bloquear usuario")
            self._salida("4. Ver recursos publicados")
            self._salida("5. Registrar categoría")
            self._salida("6. Moderar recurso")
            self._salida("7. Cerrar sesión")
            opcion = self._entrada("Seleccione una opción: ").strip()

            if opcion == "1":
                self.registrar_curso()
            elif opcion == "2":
                self.mostrar_usuarios()
            elif opcion == "3":
                self.bloquear_usuario(administrador)
            elif opcion == "4":
                self.mostrar_recursos(tuple(recurso for recurso in self._repositorio.recursos if recurso.visible))
            elif opcion == "5":
                self.registrar_categoria()
            elif opcion == "6":
                self.moderar_recurso(administrador)
            elif opcion != "7":
                self._salida("Opción no válida.")

        administrador.cerrar_sesion()

    def registrar_curso(self):
        """Pide el código y nombre del curso e informa si pudo registrarse."""
        self._salida("\n--- Registro de curso ---")
        codigo = self._entrada("Código del curso: ").strip()
        nombre = self._entrada("Nombre del curso: ").strip()

        if codigo and nombre and self._repositorio.registrar_curso(Curso(codigo, nombre)):
            self._salida("Curso registrado correctamente.")
        else:
            self._salida("No se pudo registrar el curso. Verifique que el código no esté repetido.")

    def bloquear_usuario(self, administrador):
        """Solicita a la cuenta seleccionada que se desactive y cierre su sesión."""
        usuario_id = self._entrada("Identificador del usuario que desea bloquear: ").strip()
        usuario = self._repositorio.buscar_usuario(usuario_id)

        if not usuario:
            self._salida("Usuario no encontrado.")
        elif usuario is administrador:
            self._salida("El administrador no puede bloquear su propia cuenta.")
        else:
            administrador.bloquear_usuario(usuario)
            self._salida(f"Usuario {usuario.usuario_id} bloqueado correctamente.")

    def registrar_categoria(self):
        """Pide los datos de la categoría e informa si pudo registrarse."""
        self._salida("\n--- Registro de categoría ---")
        nombre = self._entrada("Nombre de categoría: ").strip()
        descripcion = self._entrada("Descripción: ").strip()
        categoria_id = f"CAT-{len(self._repositorio.categorias) + 1:03d}"
        if nombre and self._repositorio.registrar_categoria(Categoria(categoria_id, nombre, descripcion)):
            self._salida("Categoría registrada correctamente.")
        else:
            self._salida("No se pudo registrar. El nombre debe ser único.")

    def moderar_recurso(self, administrador):
        """Recoge el identificador y el motivo antes de solicitar la moderación."""
        recurso_id = self._entrada("Identificador del recurso que desea ocultar: ").strip()
        recurso = self._repositorio.buscar_recurso(recurso_id)
        if not recurso:
            self._salida("Recurso no encontrado.")
            return
        motivo = self._entrada("Motivo de moderación: ").strip()
        accion_id = f"MOD-{len(self._repositorio.acciones_moderacion) + 1:03d}"
        accion = AccionModeracion(accion_id, administrador, recurso, motivo)
        if self._repositorio.registrar_accion_moderacion(accion):
            self._salida("Recurso ocultado y autor notificado.")
        else:
            self._salida("No se pudo registrar la acción de moderación.")

    def publicar_recurso(self, estudiante):
        """Recoge los datos del material y pide al repositorio que compruebe su publicación lógica."""
        self._salida("\n--- Publicación de recurso ---")
        titulo = self._entrada("Título: ").strip()
        descripcion = self._entrada("Descripción: ").strip()
        codigo_curso = self._entrada("Código de curso: ").strip()
        curso = self._repositorio.buscar_curso(codigo_curso)

        if not curso:
            self._salida("El curso no está registrado. Consulte al administrador.")
            return

        self._salida("Tipo de aporte: 1. Código | 2. Reporte | 3. Examen")
        tipo_aporte = self._leer_tipo_aporte()
        nombre_archivo = self._entrada("Nombre del archivo: ").strip()
        tamanio_mb = self._leer_decimal("Tamaño del archivo en MB: ")

        if not titulo or not descripcion or not tipo_aporte or tamanio_mb is None:
            self._salida("Publicación cancelada: complete los datos correctamente.")
            return

        recurso_id = f"REC-{len(self._repositorio.recursos) + 1:03d}"
        tipo_recurso = self._repositorio.buscar_tipo_recurso(tipo_aporte)
        periodo = self._repositorio.buscar_periodo_academico("2026-II")
        recurso = Recurso(
            recurso_id,
            titulo,
            descripcion,
            estudiante,
            curso,
            tipo_aporte,
            nombre_archivo,
            tamanio_mb,
            periodo_academico=periodo,
            tipo_recurso=tipo_recurso,
        )

        if self._repositorio.publicar_recurso(recurso):
            self._salida("Recurso publicado correctamente.")
        else:
            extensiones = ", ".join(Recurso.EXTENSIONES_PERMITIDAS)
            self._salida(f"No se pudo publicar. Formatos: {extensiones}; tamaño máximo: 20 MB.")

    def buscar_recursos(self):
        """Recoge los criterios de búsqueda y presenta los materiales encontrados."""
        texto = self._entrada("Palabra clave (deje vacío para todos): ").strip()
        codigo_curso = self._entrada("Código de curso (deje vacío para todos): ").strip()
        codigo_periodo = self._entrada("Periodo académico (deje vacío para todos): ").strip()
        tipo = self._entrada("Tipo (Código, Reporte o Examen; deje vacío para todos): ").strip()
        filtro = FiltroBusqueda(texto, codigo_curso, codigo_periodo, tipo)
        resultados = self._repositorio.filtrar_recursos(filtro)
        self.mostrar_recursos(resultados)

    def mostrar_recursos(self, recursos):
        """Presenta los datos de los recursos sin modificar sus objetos."""
        if not recursos:
            self._salida("No hay recursos para mostrar.")
            return

        self._salida("\n--- Recursos publicados ---")
        for recurso in recursos:
            self._salida(
                f"[{recurso.recurso_id}] {recurso.titulo} | {recurso.curso.codigo} | "
                f"{recurso.tipo_aporte} | {recurso.nombre_archivo} | {recurso.tamanio_mb} MB"
            )

    def mostrar_usuarios(self):
        """Presenta el identificador, rol y estado de las cuentas registradas."""
        self._salida("\n--- Usuarios registrados ---")
        for usuario in self._repositorio.usuarios:
            estado = "Activo" if usuario.activo else "Bloqueado"
            self._salida(f"{usuario.usuario_id} | {usuario.obtener_rol()} | {usuario.correo} | {estado}")

    def _leer_entero(self, mensaje):
        """Intenta convertir la entrada en entero y avisa cuando el formato es incorrecto."""
        valor = self._entrada(mensaje).strip()
        if valor.isdigit() and int(valor) > 0:
            return int(valor)
        return None

    def _leer_decimal(self, mensaje):
        """Intenta convertir la entrada en decimal y avisa cuando el formato es incorrecto."""
        valor = self._entrada(mensaje).strip().replace(",", ".")
        if valor.replace(".", "", 1).isdigit():
            return float(valor)
        return None

    def _leer_tipo_aporte(self):
        """Traduce la opción elegida al tipo de material que admite el dominio."""
        opciones = {"1": "Código", "2": "Reporte", "3": "Examen"}
        return opciones.get(self._entrada("Seleccione el tipo: ").strip())


    @property
    def repositorio(self):
        """Consulta repositorio sin permitir su reemplazo directo."""
        return self._repositorio

    @property
    def entrada(self):
        """Consulta entrada sin permitir su reemplazo directo."""
        return self._entrada

    @property
    def salida(self):
        """Consulta salida sin permitir su reemplazo directo."""
        return self._salida
