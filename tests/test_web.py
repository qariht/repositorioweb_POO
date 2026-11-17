"""Pruebas del servicio que respalda la interfaz web local."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.repositorio_academico import AplicacionWeb


class PruebasDeAplicacionWeb(unittest.TestCase):
    def setUp(self):
        self.directorio_temporal = TemporaryDirectory()
        self.app = AplicacionWeb(directorio_subidas=self.directorio_temporal.name)
        self.app.preparar_datos_iniciales()

    def tearDown(self):
        self.directorio_temporal.cleanup()

    def test_registra_usuario_institucional_e_inicia_sesion(self):
        exito, _ = self.app.registrar_estudiante(
            {
                "codigo": "20260001",
                "correo": "prueba@unsch.edu.pe",
                "contrasena": "clave123",
                "nombres": "Prueba",
                "apellidos": "Web",
                "semestre": "4",
            }
        )

        token = self.app.iniciar_sesion("EST-20260001", "clave123")
        self.assertTrue(exito)
        self.assertIsNotNone(token)
        self.assertEqual(self.app.usuario_por_token(token).perfil.nombres, "Prueba")

    def test_publica_un_archivo_real_y_respeta_tipo(self):
        self.app.registrar_estudiante(
            {
                "codigo": "20260002",
                "correo": "archivo@unsch.edu.pe",
                "contrasena": "clave123",
                "nombres": "Archivo",
                "apellidos": "Prueba",
                "semestre": "4",
            }
        )
        estudiante = self.app.repositorio.buscar_usuario("EST-20260002")
        estudiante.autenticar("clave123")

        exito, _, recurso = self.app.publicar_recurso(
            estudiante,
            {"titulo": "Herencia", "descripcion": "Ejemplo", "curso": "IS-282", "tipo": "Código", "periodo": "2026-II", "categoria": "Apuntes"},
            {"nombre": "ejemplo.py", "contenido": b"class Hija(Padre):\n    pass\n"},
        )

        self.assertTrue(exito)
        self.assertTrue(recurso.visible)
        self.assertTrue(Path(recurso.archivo_adjunto.ruta_archivo).is_file())
        self.assertEqual(recurso.categorias[0].nombre, "Apuntes")

    def test_rechaza_archivo_que_no_corresponde_al_tipo(self):
        self.app.registrar_estudiante(
            {
                "codigo": "20260003",
                "correo": "restriccion@unsch.edu.pe",
                "contrasena": "clave123",
                "nombres": "Regla",
                "apellidos": "Archivo",
                "semestre": "4",
            }
        )
        estudiante = self.app.repositorio.buscar_usuario("EST-20260003")
        estudiante.autenticar("clave123")

        exito, mensaje, recurso = self.app.publicar_recurso(
            estudiante,
            {"titulo": "No válido", "descripcion": "Ejemplo", "curso": "IS-282", "tipo": "Código", "periodo": "2026-II", "categoria": ""},
            {"nombre": "documento.pdf", "contenido": b"contenido"},
        )

        self.assertFalse(exito)
        self.assertIn("Archivo inválido", mensaje)
        self.assertIsNone(recurso)


if __name__ == "__main__":
    unittest.main()
