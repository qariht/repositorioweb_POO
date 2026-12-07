"""Conversión entre los objetos del repositorio y sus datos persistentes."""

from datetime import date, datetime

from .accion_moderacion import AccionModeracion
from .categoria import Categoria
from .curso import Curso
from .periodo_academico import PeriodoAcademico
from .perfil import Perfil
from .recurso import Recurso
from .repositorio import RepositorioAcademico
from .tipo_recurso import TipoRecurso
from .usuario import Administrador, Estudiante, Usuario


def _datos_usuario(usuario):
    """Extrae la información persistente de la cuenta respetando los datos propios de cada rol."""
    datos = usuario.datos_de_acceso()
    if isinstance(usuario, Estudiante):
        datos.update(
            codigo=usuario.codigo_estudiante,
            semestre=usuario.semestre,
            cursos_aprobados=usuario.cursos_aprobados,
            perfil=usuario.perfil.ver_perfil() if usuario.perfil else None,
        )
    if isinstance(usuario, Administrador):
        datos["codigo"] = usuario.codigo_administrador
    return datos


def _datos_recurso(recurso):
    """Convierte el recurso en datos simples; las relaciones se representan mediante identificadores."""
    return {
        "id": recurso.recurso_id,
        "titulo": recurso.titulo,
        "descripcion": recurso.descripcion,
        "autor": recurso.autor.usuario_id,
        "curso": recurso.curso.codigo,
        "tipo_aporte": recurso.tipo_aporte,
        "periodo": recurso.periodo_academico.codigo if recurso.periodo_academico else None,
        "tipo": recurso.tipo_recurso.nombre if recurso.tipo_recurso else None,
        "archivo": recurso.nombre_archivo,
        "tamanio_mb": recurso.tamanio_mb,
        "ruta": recurso.archivo_adjunto.ruta_archivo,
        "publicado": recurso.publicado,
        "categorias": [categoria.categoria_id for categoria in recurso.categorias],
    }


def capturar_estado(repositorio):
    """Construye la representación del repositorio que se puede guardar como JSON."""
    return {
        "version": 1,
        "nombre": repositorio.nombre,
        "usuarios": [_datos_usuario(usuario) for usuario in repositorio.usuarios],
        "cursos": [
            {"codigo": curso.codigo, "nombre": curso.nombre, "activo": curso.activo}
            for curso in repositorio.cursos
        ],
        "periodos": [
            {
                "codigo": periodo.codigo,
                "inicio": periodo.fecha_inicio.isoformat(),
                "fin": periodo.fecha_fin.isoformat(),
            }
            for periodo in repositorio.periodos_academicos
        ],
        "tipos": [
            {"id": tipo.tipo_id, "nombre": tipo.nombre, "extensiones": tipo.extensiones_permitidas}
            for tipo in repositorio.tipos_recurso
        ],
        "categorias": [
            {"id": categoria.categoria_id, "nombre": categoria.nombre, "descripcion": categoria.descripcion}
            for categoria in repositorio.categorias
        ],
        "recursos": [_datos_recurso(recurso) for recurso in repositorio.recursos],
        "moderacion": [
            {
                "id": accion.accion_id,
                "administrador": accion.administrador.usuario_id,
                "recurso": accion.recurso.recurso_id,
                "motivo": accion.motivo,
                "fecha": accion.fecha.isoformat(),
            }
            for accion in repositorio.acciones_moderacion
        ],
    }


def _restaurar_usuario(datos, sesiones_activas):
    """Reconstruye la subclase correspondiente al rol y rechaza roles desconocidos."""
    usuario_id, correo, resumen = datos["id"], datos["correo"], datos["hash"]
    if datos["rol"] == "Estudiante":
        usuario = Estudiante(
            usuario_id, datos["codigo"], correo, None, datos["semestre"], contrasena_hash=resumen
        )
        for codigo in datos["cursos_aprobados"]:
            usuario.agregar_curso_aprobado(codigo)
        perfil = datos["perfil"]
        if perfil:
            Perfil(perfil["perfil_id"], usuario, perfil["nombres"], perfil["apellidos"], perfil["biografia"])
    elif datos["rol"] == "Administrador":
        usuario = Administrador(usuario_id, datos["codigo"], correo, None, contrasena_hash=resumen)
    elif datos["rol"] == "Usuario":
        usuario = Usuario(usuario_id, datos["nombre"], correo, None, contrasena_hash=resumen)
    else:
        raise ValueError("Rol guardado desconocido.")
    usuario.recuperar_acceso(datos, usuario_id in sesiones_activas)
    return usuario


def restaurar_repositorio(estado, sesiones_activas=()):
    """Reconstruye primero las entidades y después sus relaciones a partir del estado guardado."""
    if estado["version"] != 1:
        raise ValueError("Versión de datos incompatible.")
    repositorio = RepositorioAcademico(estado["nombre"])
    for datos in estado["usuarios"]:
        if not repositorio.registrar_usuario(_restaurar_usuario(datos, sesiones_activas)):
            raise ValueError("Cuenta guardada inválida o duplicada.")
    for datos in estado["cursos"]:
        repositorio.registrar_curso(Curso(**datos))
    for datos in estado["periodos"]:
        repositorio.registrar_periodo_academico(
            PeriodoAcademico(datos["codigo"], date.fromisoformat(datos["inicio"]), date.fromisoformat(datos["fin"]))
        )
    for datos in estado["tipos"]:
        repositorio.registrar_tipo_recurso(TipoRecurso(datos["id"], datos["nombre"], datos["extensiones"]))
    categorias = {}
    for datos in estado["categorias"]:
        categoria = Categoria(datos["id"], datos["nombre"], datos["descripcion"])
        repositorio.registrar_categoria(categoria)
        categorias[categoria.categoria_id] = categoria

    usuarios = {usuario.usuario_id: usuario for usuario in repositorio.usuarios}
    cursos = {curso.codigo: curso for curso in repositorio.cursos}
    periodos = {periodo.codigo: periodo for periodo in repositorio.periodos_academicos}
    tipos = {tipo.nombre: tipo for tipo in repositorio.tipos_recurso}
    recursos = {}
    for datos in estado["recursos"]:
        recurso = Recurso(
            datos["id"], datos["titulo"], datos["descripcion"], usuarios[datos["autor"]],
            cursos[datos["curso"]], datos["tipo_aporte"], datos["archivo"], datos["tamanio_mb"],
            periodos[datos["periodo"]] if datos["periodo"] else None,
            tipos[datos["tipo"]] if datos["tipo"] else None,
            datos["ruta"], publicado=datos["publicado"],
        )
        recursos[recurso.recurso_id] = recurso
        for categoria_id in datos["categorias"]:
            categorias[categoria_id].agregar_recurso(recurso)
    acciones = [
        AccionModeracion(
            datos["id"], usuarios[datos["administrador"]], recursos[datos["recurso"]], datos["motivo"],
            fecha=datetime.fromisoformat(datos["fecha"]), registrada=True,
        )
        for datos in estado["moderacion"]
    ]
    repositorio.cargar_historial(recursos.values(), acciones)
    return repositorio
