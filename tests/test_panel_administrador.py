"""Comprueba navegación, permisos y formularios del panel administrativo por HTTP."""
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlencode
from test_persistencia import (
    servidor_local, solicitar, formulario, DATOS_ESTUDIANTE, CLAVE_ADMIN_PRUEBA,
)


class PruebasDePanelAdministrador(unittest.TestCase):
    def login(self, manejador, identificador, clave):
        estado, cabeceras, _ = formulario(manejador, '/login', {
            'usuario_id': identificador, 'contrasena': clave,
        })
        self.assertEqual(estado, 303)
        return cabeceras['Set-Cookie'].split(';', 1)[0]

    def test_secciones_y_moderacion_sin_materiales(self):
        with TemporaryDirectory() as carpeta, servidor_local(carpeta) as manejador:
            cookie = self.login(manejador, 'ADM001', CLAVE_ADMIN_PRUEBA)
            for seccion, contenido in (
                ('resumen', 'Usuarios registrados'), ('usuarios', 'Usuarios registrados'),
                ('recursos', 'Materiales publicados'), ('categorias', 'Nueva categoría'),
                ('moderacion', 'No hay recursos visibles'),
            ):
                with self.subTest(seccion=seccion):
                    estado, _, pagina = solicitar(manejador, 'GET', '/panel?seccion='+seccion, cabeceras={'Cookie':cookie})
                    self.assertEqual(estado, 200)
                    texto = pagina.decode()
                    self.assertIn(contenido, texto)
                    self.assertIn(f'href="/panel?seccion={seccion}" aria-current="page"', texto)
                    self.assertIn('id="menu-admin"', texto)
            _, _, pagina = solicitar(manejador, 'GET', '/panel?seccion=moderacion', cabeceras={'Cookie':cookie})
            self.assertIn(b'<button disabled>', pagina)
            _, _, pagina = solicitar(manejador, 'GET', '/panel?seccion=desconocida', cabeceras={'Cookie':cookie})
            self.assertIn(b'<h1>Resumen</h1>', pagina)

    def test_no_expone_panel_a_visitante_o_estudiante(self):
        with TemporaryDirectory() as carpeta, servidor_local(carpeta) as manejador:
            self.assertEqual(solicitar(manejador, 'GET', '/panel?seccion=usuarios')[0], 303)
            formulario(manejador, '/registro', DATOS_ESTUDIANTE)
            cookie = self.login(manejador, 'EST-'+DATOS_ESTUDIANTE['codigo'], DATOS_ESTUDIANTE['contrasena'])
            _, _, pagina = solicitar(manejador, 'GET', '/panel?seccion=usuarios', cabeceras={'Cookie':cookie})
            self.assertNotIn(b'id="menu-admin"', pagina)
            self.assertNotIn(b'<caption>Usuarios registrados', pagina)
            _, cabeceras, _ = formulario(manejador, '/categoria', {'nombre':'No autorizada'}, cookie)
            self.assertNotIn('seccion=categorias', cabeceras['Location'])

    def test_categoria_escapa_texto_y_conserva_seccion(self):
        with TemporaryDirectory() as carpeta, servidor_local(carpeta) as manejador:
            cookie = self.login(manejador, 'ADM001', CLAVE_ADMIN_PRUEBA)
            _, cabeceras, _ = formulario(manejador, '/categoria', {'nombre':'<script>ejemplo</script>'}, cookie)
            self.assertIn('/panel?seccion=categorias', cabeceras['Location'])
            _, _, pagina = solicitar(manejador, 'GET', '/panel?seccion=categorias', cabeceras={'Cookie':cookie})
            self.assertIn(b'&lt;script&gt;ejemplo&lt;/script&gt;', pagina)
            self.assertNotIn(b'<script>ejemplo</script>', pagina)
