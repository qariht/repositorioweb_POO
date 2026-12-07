"""Pruebas de los límites entre los objetos y el código que los utiliza."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from src.repositorio_academico import Curso, Estudiante, Perfil, Recurso, RepositorioAcademico
from src.repositorio_academico.archivo_adjunto import ArchivoAdjunto
from src.repositorio_academico.almacenamiento import AlmacenamientoLocal, ErrorAlmacenamiento
from src.repositorio_academico.web_local import AplicacionWeb


class PruebasDeEncapsulamiento(unittest.TestCase):
    def setUp(self):
        self.alumno = Estudiante('U1', 'DEMO', 'demo@unsch.edu.pe', 'secreta', 4)
        self.curso = Curso('IS-282', 'POO')
        self.recurso = Recurso('R1', 'Apuntes', 'Ejemplo', self.alumno, self.curso, 'Reporte', 'x.pdf', 1)

    def test_identidad_y_relaciones_no_se_reemplazan(self):
        for objeto, atributo in ((self.alumno, 'usuario_id'), (self.alumno, 'correo'),
                (self.curso, 'codigo'), (self.curso, 'activo'),
                (self.recurso, 'autor'), (self.recurso, 'archivo_adjunto')):
            with self.subTest(atributo=atributo):
                anterior = getattr(objeto, atributo)
                with self.assertRaises(AttributeError):
                    setattr(objeto, atributo, None)
                self.assertEqual(getattr(objeto, atributo), anterior)

    def test_semestre_invalido_no_cambia_el_anterior(self):
        for valor in (0, -1, True, '4', None):
            with self.assertRaises(ValueError):
                self.alumno.semestre = valor
            self.assertEqual(self.alumno.semestre, 4)
        self.alumno.semestre = 5
        self.assertEqual(self.alumno.semestre, 5)

    def test_perfil_no_actualiza_solo_una_parte(self):
        perfil = Perfil('P1', self.alumno, 'Ana', 'Quispe')
        self.assertFalse(perfil.actualizar_informacion(nombres='Otra', apellidos=' '))
        self.assertEqual(perfil.nombres, 'Ana')
        self.assertFalse(perfil.actualizar_informacion(biografia=123))
        self.assertTrue(perfil.actualizar_informacion(nombres=' Qariht '))
        self.assertEqual(perfil.nombres, 'Qariht')

    def test_relaciones_ajenas_y_publicacion_duplicada(self):
        otro = Estudiante('U2', 'OTRO', 'otro@unsch.edu.pe', 'secreta', 4)
        perfil = Perfil('P1', self.alumno, 'Ana', 'Quispe')
        with self.assertRaises(ValueError):
            otro.asignar_perfil(perfil)
        with self.assertRaises(ValueError):
            otro.registrar_recurso(self.recurso)
        repo = RepositorioAcademico('Prueba')
        repo.registrar_usuario(self.alumno)
        repo.registrar_curso(self.curso)
        self.assertTrue(repo.publicar_recurso(self.recurso))
        self.assertFalse(repo.publicar_recurso(self.recurso))
        copia = list(self.alumno.recursos_publicados)
        copia.clear()
        self.assertEqual(len(self.alumno.recursos_publicados), 1)

    def test_tamanios_invalidos_y_rutas_fuera_del_directorio(self):
        for valor in (True, float('nan'), float('inf'), -1, '1'):
            self.assertFalse(ArchivoAdjunto('x.pdf', valor).validar_tamanio())
        with TemporaryDirectory() as carpeta:
            almacen = AlmacenamientoLocal(carpeta)
            with self.assertRaises(ErrorAlmacenamiento):
                almacen.guardar_archivo('../fuera.pdf', b'datos')
            with self.assertRaises(AttributeError):
                almacen.directorio = Path('/tmp')

    def test_la_copia_de_sesiones_no_modifica_las_sesiones_reales(self):
        with TemporaryDirectory() as carpeta:
            app = AplicacionWeb(directorio_subidas=carpeta)
            app.preparar_datos_iniciales()
            app.registrar_estudiante({'codigo':'DEMO', 'correo':'demo@unsch.edu.pe',
                'nombres':'Ana', 'apellidos':'Quispe', 'semestre':'4', 'contrasena':'secreta'})
            token = app.iniciar_sesion('EST-DEMO', 'secreta')
            copia = app.sesiones
            copia.clear()
            self.assertIsNotNone(app.usuario_por_token(token))
            app.cerrar_sesion(token)
            self.assertIsNone(app.usuario_por_token(token))
