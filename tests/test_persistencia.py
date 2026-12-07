"""Pruebas de reinicio, restricciones y comunicación con Supabase."""

from contextlib import contextmanager
from http.client import HTTPResponse
from io import BytesIO
import json
from os import environ
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from src.repositorio_academico import AplicacionWeb
from src.repositorio_academico.almacenamiento import (
    AlmacenamientoLocal,
    AlmacenamientoSupabase,
    ConflictoGuardado,
    ErrorAlmacenamiento,
)
from src.repositorio_academico.web_local import MAXIMO_CARGA, ManejadorWeb


DATOS_ESTUDIANTE = {
    "codigo": "20260004",
    "correo": "prueba@unsch.edu.pe",
    "contrasena": "clave-local-de-prueba",
    "nombres": "Alumno",
    "apellidos": "Prueba",
    "semestre": "4",
}
DATOS_RECURSO = {
    "titulo": "Guía de POO",
    "descripcion": "Material de prueba",
    "curso": "IS-282",
    "tipo": "Reporte",
    "periodo": "2026-II",
    "categoria": "Apuntes",
}
ARCHIVO_PDF = {"nombre": "guía.pdf", "contenido": b"%PDF-1.7\r\n\x00\xff%%EOF\r\n"}
CLAVE_ADMIN_PRUEBA = "clave-admin-de-prueba"


@contextmanager
def servidor_local(directorio):
    with patch.dict(environ, {"REPOSITORIO_CLAVE_ADMIN": CLAVE_ADMIN_PRUEBA}):
        app = AplicacionWeb(directorio_subidas=directorio)
        app.preparar_datos_iniciales()

    class ManejadorDePrueba(ManejadorWeb):
        aplicacion = app

    yield ManejadorDePrueba


class ConexionEnMemoria:
    def __init__(self, entrada):
        self.entrada = entrada
        self.salida = bytearray()

    def makefile(self, modo, *args):
        return BytesIO(self.entrada)

    def sendall(self, contenido):
        self.salida.extend(contenido)


def solicitar(manejador, metodo, ruta, datos=None, cabeceras=None):
    cuerpo = datos.encode() if isinstance(datos, str) else datos or b""
    cabeceras = {"Content-Length": len(cuerpo), **(cabeceras or {})}
    lineas = [f"{metodo} {ruta} HTTP/1.0", *(f"{clave}: {valor}" for clave, valor in cabeceras.items())]
    conexion = ConexionEnMemoria(("\r\n".join(lineas) + "\r\n\r\n").encode() + cuerpo)
    manejador(conexion, ("127.0.0.1", 0), None)
    respuesta = HTTPResponse(ConexionEnMemoria(bytes(conexion.salida)))
    respuesta.begin()
    return respuesta.status, dict(respuesta.getheaders()), respuesta.read()


def formulario(puerto, ruta, datos, cookie=None):
    cabeceras = {"Content-Type": "application/x-www-form-urlencoded"}
    if cookie:
        cabeceras["Cookie"] = cookie
    return solicitar(puerto, "POST", ruta, urlencode(datos), cabeceras)


def publicar_pdf(puerto, cookie):
    limite = "borde-prueba"
    cuerpo = bytearray()
    for campo, valor in DATOS_RECURSO.items():
        cuerpo.extend(
            f'--{limite}\r\nContent-Disposition: form-data; name="{campo}"\r\n\r\n{valor}\r\n'.encode()
        )
    cuerpo.extend(
        f'--{limite}\r\nContent-Disposition: form-data; name="archivo"; filename="{ARCHIVO_PDF["nombre"]}"\r\n'
        "Content-Type: application/pdf\r\n\r\n".encode()
    )
    cuerpo.extend(ARCHIVO_PDF["contenido"])
    cuerpo.extend(f"\r\n--{limite}--\r\n".encode())
    cabeceras = {"Content-Type": f"multipart/form-data; boundary={limite}", "Cookie": cookie}
    return solicitar(puerto, "POST", "/publicar", bytes(cuerpo), cabeceras)


class PruebasDePersistencia(unittest.TestCase):
    def test_cuenta_descarga_y_moderacion_sobreviven_al_reinicio(self):
        with TemporaryDirectory() as directorio:
            with servidor_local(directorio) as puerto:
                estado, encabezados, _ = formulario(puerto, "/registro", DATOS_ESTUDIANTE)
                self.assertEqual(estado, 303)
                self.assertIn("/login?", encabezados["Location"])
                cookie_anterior = self.iniciar_sesion(puerto, "EST-20260004", DATOS_ESTUDIANTE["contrasena"])
                estado, encabezados, _ = publicar_pdf(puerto, cookie_anterior)
                self.assertEqual(estado, 303)
                self.assertIn("publicado", encabezados["Location"])

            with servidor_local(directorio) as puerto:
                descarga = "/descargar?id=REC-001"
                self.assertEqual(solicitar(puerto, "GET", descarga, cabeceras={"Cookie": cookie_anterior})[0], 403)
                cookie = self.iniciar_sesion(puerto, "EST-20260004", DATOS_ESTUDIANTE["contrasena"])
                estado, encabezados, contenido = solicitar(puerto, "GET", descarga, cabeceras={"Cookie": cookie})
                self.assertEqual(estado, 200)
                self.assertIn("gu%C3%ADa.pdf", encabezados["Content-Disposition"])
                self.assertEqual(contenido, ARCHIVO_PDF["contenido"])
                _, _, panel = solicitar(puerto, "GET", "/panel", cabeceras={"Cookie": cookie})
                self.assertIn(b"Alumno Prueba", panel)
                self.assertIn(b"Apuntes", panel)
                moderacion = {"recurso_id": "REC-001", "motivo": "Duplicado"}
                formulario(puerto, "/moderar", moderacion, cookie)
                self.assertEqual(solicitar(puerto, "GET", descarga, cabeceras={"Cookie": cookie})[0], 200)
                admin = self.iniciar_sesion(puerto, "ADM001", CLAVE_ADMIN_PRUEBA)
                formulario(puerto, "/moderar", moderacion, admin)

            with servidor_local(directorio) as puerto:
                cookie = self.iniciar_sesion(puerto, "EST-20260004", DATOS_ESTUDIANTE["contrasena"])
                self.assertEqual(solicitar(puerto, "GET", descarga, cabeceras={"Cookie": cookie})[0], 403)
                _, _, panel = solicitar(puerto, "GET", "/panel", cabeceras={"Cookie": cookie})
                self.assertIn(b"Motivo: Duplicado", panel)
                self.assertEqual(panel.count(b"Motivo: Duplicado"), 1)

            estado_guardado = (Path(directorio) / "repositorio.json").read_text(encoding="utf-8")
            self.assertNotIn(DATOS_ESTUDIANTE["contrasena"], estado_guardado)
            self.assertNotIn(CLAVE_ADMIN_PRUEBA, estado_guardado)
            self.assertNotIn(cookie.split("=", maxsplit=1)[1], estado_guardado)

    def iniciar_sesion(self, puerto, identificador, clave):
        estado, encabezados, _ = formulario(
            puerto, "/login", {"usuario_id": identificador, "contrasena": clave}
        )
        self.assertEqual(estado, 303)
        return encabezados["Set-Cookie"].split(";", maxsplit=1)[0]

    def test_restricciones_y_limite_exacto(self):
        with TemporaryDirectory() as directorio:
            app = AplicacionWeb(directorio_subidas=directorio)
            app.preparar_datos_iniciales()
            for correo in ("alumno@example.com", "@unsch.edu.pe", "alumno@@unsch.edu.pe"):
                self.assertFalse(app.registrar_estudiante({**DATOS_ESTUDIANTE, "correo": correo})[0])
            self.assertFalse(Path(directorio, "repositorio.json").exists())
            self.assertTrue(app.registrar_estudiante(DATOS_ESTUDIANTE)[0])
            estudiante = app.usuario_por_token(app.iniciar_sesion("EST-20260004", DATOS_ESTUDIANTE["contrasena"]))
            self.assertFalse(app.publicar_recurso(estudiante, DATOS_RECURSO, {"nombre": "guia.exe", "contenido": b"x"})[0])
            self.assertFalse(
                app.publicar_recurso(
                    estudiante, DATOS_RECURSO, {"nombre": "guia.pdf", "contenido": b"x" * (MAXIMO_CARGA + 1)}
                )[0]
            )
            self.assertEqual(app.repositorio.recursos, ())
            self.assertEqual(list(Path(directorio).iterdir()), [Path(directorio, "repositorio.json")])
            self.assertTrue(
                app.publicar_recurso(
                    estudiante, DATOS_RECURSO, {"nombre": "guia.pdf", "contenido": b"x" * MAXIMO_CARGA}
                )[0]
            )

    def test_un_fallo_al_guardar_no_deja_publicacion_ni_archivo(self):
        with TemporaryDirectory() as directorio:
            almacenamiento = AlmacenamientoLocal(directorio)
            app = AplicacionWeb(almacenamiento=almacenamiento)
            app.preparar_datos_iniciales()
            app.registrar_estudiante(DATOS_ESTUDIANTE)
            token = app.iniciar_sesion("EST-20260004", DATOS_ESTUDIANTE["contrasena"])
            with patch.object(almacenamiento, "guardar_estado", side_effect=ErrorAlmacenamiento("Fallo simulado")):
                with self.assertLogs("src.repositorio_academico.aplicacion_web", level="WARNING"):
                    resultado = app.publicar_recurso(app.usuario_por_token(token), DATOS_RECURSO, ARCHIVO_PDF)
            self.assertFalse(resultado[0])
            self.assertEqual(app.repositorio.recursos, ())
            self.assertEqual(app.usuario_por_token(token).recursos_publicados, ())
            self.assertEqual(list(almacenamiento.directorio.iterdir()), [almacenamiento.ruta_estado])
            self.assertTrue(app.publicar_recurso(app.usuario_por_token(token), DATOS_RECURSO, ARCHIVO_PDF)[0])


class PruebasDeClienteSupabase(unittest.TestCase):
    def test_persiste_estado_y_adjuntos_con_la_api(self):
        almacenamiento = AlmacenamientoSupabase("https://proyecto.supabase.co", "sb_secret_prueba", "materiales")
        revision_inicial = "1a3ca472-ae86-4c06-9975-3e78a5028431"
        estado_remoto = {"revision": revision_inicial, "estado": None}
        objetos = {}

        def responder(solicitud, timeout):
            self.assertEqual(solicitud.get_header("Apikey"), "sb_secret_prueba")
            self.assertEqual(timeout, 15)
            partes = urlsplit(solicitud.full_url)
            ruta = partes.path
            metodo = solicitud.get_method()
            if ruta == "/rest/v1/repositorio_estado":
                if metodo == "PATCH":
                    self.assertEqual(solicitud.get_header("Prefer"), "return=representation")
                    query = parse_qs(partes.query)
                    if query["revision"] != [f"eq.{estado_remoto['revision']}"]:
                        return BytesIO(b"[]")
                    estado_remoto.update(json.loads(solicitud.data))
                return BytesIO(json.dumps([estado_remoto]).encode())
            if metodo == "POST":
                self.assertEqual(ruta, "/storage/v1/object/materiales/adjunto.pdf")
                self.assertEqual(solicitud.get_header("X-upsert"), "false")
                objetos["adjunto.pdf"] = solicitud.data
                return BytesIO(b"{}")
            if metodo == "GET":
                self.assertEqual(ruta, "/storage/v1/object/authenticated/materiales/adjunto.pdf")
                return BytesIO(objetos["adjunto.pdf"])
            self.assertEqual((metodo, ruta), ("DELETE", "/storage/v1/object/materiales"))
            self.assertEqual(json.loads(solicitud.data), {"prefixes": ["adjunto.pdf"]})
            del objetos["adjunto.pdf"]
            return BytesIO(b"[]")

        with patch("src.repositorio_academico.almacenamiento.urlopen", side_effect=responder):
            self.assertIsNone(almacenamiento.cargar_estado())
            ubicacion = almacenamiento.guardar_archivo("adjunto.pdf", ARCHIVO_PDF["contenido"])
            almacenamiento.guardar_estado({"adjunto": ubicacion})
            otro = AlmacenamientoSupabase("https://proyecto.supabase.co", "sb_secret_prueba", "materiales")
            self.assertEqual(otro.cargar_estado(), {"adjunto": "adjunto.pdf"})
            self.assertEqual(otro.leer_archivo(ubicacion), ARCHIVO_PDF["contenido"])
            otro.guardar_estado({"adjunto": ubicacion, "visible": False})
            with self.assertRaises(ConflictoGuardado):
                almacenamiento.guardar_estado({"adjunto": ubicacion, "visible": True})
            otro.eliminar_archivo(ubicacion)
            self.assertEqual(objetos, {})
