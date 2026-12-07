"""Pruebas del avance inicial."""

import unittest
from datetime import date

from src.repositorio_academico import (
    AccionModeracion,
    Administrador,
    Categoria,
    Curso,
    Estudiante,
    FiltroBusqueda,
    PeriodoAcademico,
    Perfil,
    Recurso,
    RepositorioAcademico,
    TipoRecurso,
    Usuario,
)
from src.repositorio_academico.estado_repositorio import capturar_estado, restaurar_repositorio


class PruebasDeUsuarios(unittest.TestCase):
    def setUp(self):
        self.estudiante = Estudiante("U001", "20251001", "ana@unsch.edu.pe", "secreta", 4)

    def test_estudiante_hereda_de_usuario(self):
        self.assertIsInstance(self.estudiante, Usuario)
        self.assertEqual(self.estudiante.obtener_rol(), "Estudiante")

    def test_autenticacion_y_correo_institucional(self):
        self.assertTrue(self.estudiante.tiene_correo_institucional())
        self.assertTrue(self.estudiante.autenticar("secreta"))
        self.assertFalse(self.estudiante.autenticar("incorrecta"))

    def test_repositorio_autentica_usuario_registrado(self):
        repositorio = RepositorioAcademico("Repositorio de prueba")
        repositorio.registrar_usuario(self.estudiante)

        self.assertIs(repositorio.autenticar_usuario("U001", "secreta"), self.estudiante)
        self.assertIsNone(repositorio.autenticar_usuario("U001", "incorrecta"))

    def test_administrador_puede_bloquear_usuario(self):
        administrador = Administrador("A001", "ADM01", "admin@unsch.edu.pe", "clave")
        administrador.bloquear_usuario(self.estudiante)
        self.assertFalse(self.estudiante.activo)
        self.assertFalse(self.estudiante.autenticar("secreta"))

    def test_perfil_se_asigna_al_estudiante(self):
        perfil = Perfil("P001", self.estudiante, "Ana", "Quispe", "Estudiante de Sistemas")

        self.assertIs(self.estudiante.perfil, perfil)
        self.assertEqual(perfil.ver_perfil()["nombres"], "Ana")


class PruebasDeRecursos(unittest.TestCase):
    def setUp(self):
        self.repositorio = RepositorioAcademico("Repositorio de prueba")
        self.curso = Curso("IS-282", "Programación Orientada a Objetos")
        self.estudiante = Estudiante("U001", "20251001", "ana@unsch.edu.pe", "secreta", 4)
        self.repositorio.registrar_curso(self.curso)
        self.repositorio.registrar_usuario(self.estudiante)

    def crear_recurso(self, nombre_archivo="herencia.py", tamanio_mb=1, recurso_id="R001"):
        return Recurso(
            recurso_id,
            "Guía de herencia",
            "Ejemplo básico de herencia simple.",
            self.estudiante,
            self.curso,
            "Código",
            nombre_archivo,
            tamanio_mb,
        )

    def test_publica_recurso_valido_y_lo_encuentra(self):
        recurso = self.crear_recurso()
        self.assertTrue(self.repositorio.publicar_recurso(recurso))
        self.assertTrue(recurso.publicado)
        self.assertEqual(self.repositorio.buscar_recursos("herencia"), [recurso])
        self.assertEqual(self.estudiante.recursos_publicados, (recurso,))

    def test_no_publica_archivo_con_formato_o_tamanio_invalido(self):
        archivo_no_permitido = self.crear_recurso("notas.docx")
        archivo_grande = self.crear_recurso("material.pdf", 20.1)

        self.assertFalse(self.repositorio.publicar_recurso(archivo_no_permitido))
        self.assertFalse(self.repositorio.publicar_recurso(archivo_grande))

    def test_no_registra_correo_externo(self):
        externo = Estudiante("U002", "20251002", "externo@gmail.com", "clave", 4)
        self.assertFalse(self.repositorio.registrar_usuario(externo))

    def test_busca_recursos_por_curso(self):
        recurso = self.crear_recurso("poo.pdf")
        self.repositorio.publicar_recurso(recurso)

        self.assertEqual(self.repositorio.buscar_recursos(codigo_curso="IS-282"), [recurso])
        self.assertEqual(self.repositorio.buscar_recursos(codigo_curso="IS-999"), [])

    def test_recupera_por_identificador_en_orden_y_filtra_los_ocultos(self):
        primero = self.crear_recurso(recurso_id="R002")
        segundo = self.crear_recurso(recurso_id="R001")
        self.assertTrue(self.repositorio.publicar_recurso(primero))
        self.assertTrue(self.repositorio.publicar_recurso(segundo))
        primero.ocultar()

        restaurado = restaurar_repositorio(capturar_estado(self.repositorio))
        oculto = restaurado.buscar_recurso("R002")
        visible = restaurado.buscar_recurso("R001")
        self.assertFalse(oculto.visible)
        self.assertEqual(restaurado.recursos, (oculto, visible))
        self.assertEqual(restaurado.buscar_usuario(self.estudiante.usuario_id).recursos_publicados, (oculto, visible))
        self.assertEqual(restaurado.filtrar_recursos(FiltroBusqueda()), [visible])
        self.assertIsNone(restaurado.buscar_recurso("R003"))

    def test_historial_rechaza_identificadores_repetidos_antes_de_cargar(self):
        primero = self.crear_recurso()
        repetido = self.crear_recurso()
        with self.assertRaises(ValueError):
            self.repositorio.cargar_historial((primero, repetido), ())
        self.assertEqual(self.repositorio.recursos, ())
        self.assertEqual(self.estudiante.recursos_publicados, ())

    def test_filtra_por_periodo_y_tipo_de_recurso(self):
        periodo = PeriodoAcademico("2026-II", date(2026, 9, 7), date(2026, 12, 26))
        tipo = TipoRecurso("TIP001", "Código", [".py", ".zip"])
        self.repositorio.registrar_periodo_academico(periodo)
        self.repositorio.registrar_tipo_recurso(tipo)
        recurso = Recurso(
            "R001",
            "Guía de herencia",
            "Ejemplo básico de herencia simple.",
            self.estudiante,
            self.curso,
            "Código",
            "herencia.py",
            1,
            periodo,
            tipo,
        )
        self.repositorio.publicar_recurso(recurso)

        filtro = FiltroBusqueda("herencia", "IS-282", "2026-II", "Código")
        self.assertEqual(self.repositorio.filtrar_recursos(filtro), [recurso])

    def test_categoria_y_moderacion_ocultan_el_recurso_y_notifican(self):
        recurso = self.crear_recurso()
        self.repositorio.publicar_recurso(recurso)
        categoria = Categoria("CAT001", "Apuntes", "Material de estudio")
        self.repositorio.registrar_categoria(categoria)
        categoria.agregar_recurso(recurso)

        administrador = Administrador("A001", "ADM01", "admin@unsch.edu.pe", "clave-admin")
        self.repositorio.registrar_usuario(administrador)
        administrador.autenticar("clave-admin")
        accion = AccionModeracion("MOD001", administrador, recurso, "Archivo duplicado")

        self.assertTrue(self.repositorio.registrar_accion_moderacion(accion))
        self.assertFalse(recurso.visible)
        self.assertEqual(recurso.categorias, (categoria,))
        self.assertIn("Archivo duplicado", self.estudiante.notificaciones[0])


if __name__ == "__main__":
    unittest.main()
