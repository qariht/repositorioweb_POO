"""Almacenamiento intercambiable para los datos y archivos del repositorio."""

from abc import ABC, abstractmethod
from http.client import HTTPException
import json
from os import environ
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4


class ErrorAlmacenamiento(RuntimeError):
    """El almacenamiento no pudo completar una operación."""


class GuardadoIncierto(ErrorAlmacenamiento):
    """Se perdió la confirmación del guardado en Supabase."""


class ConflictoGuardado(ErrorAlmacenamiento):
    """Otra instancia guardó una versión más reciente."""


class Almacenamiento(ABC):
    @abstractmethod
    def cargar_estado(self):
        """Recupera el estado, o devuelve None en un almacenamiento nuevo."""

    @abstractmethod
    def guardar_estado(self, estado):
        """Guarda los datos del repositorio como una unidad."""

    @abstractmethod
    def guardar_archivo(self, clave, contenido):
        """Guarda los bytes de un adjunto y devuelve su ubicación."""

    @abstractmethod
    def leer_archivo(self, ubicacion):
        """Devuelve los bytes o informa que el archivo no está disponible."""

    @abstractmethod
    def eliminar_archivo(self, ubicacion):
        """Retira un archivo que no llegó a publicarse."""


class AlmacenamientoLocal(Almacenamiento):
    def __init__(self, directorio_subidas=None):
        self.directorio = Path(directorio_subidas or "uploads").resolve()
        self.ruta_estado = (
            self.directorio / "repositorio.json" if directorio_subidas else Path("data/repositorio.json")
        ).resolve()

    def cargar_estado(self):
        try:
            return json.loads(self.ruta_estado.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as error:
            raise ErrorAlmacenamiento("No se pudo leer el repositorio local.") from error

    def guardar_estado(self, estado):
        ruta_temporal = None
        try:
            self.ruta_estado.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.ruta_estado.parent, delete=False
            ) as archivo:
                ruta_temporal = Path(archivo.name)
                json.dump(estado, archivo, ensure_ascii=False)
            ruta_temporal.replace(self.ruta_estado)
        except OSError as error:
            raise ErrorAlmacenamiento("No se pudo escribir el repositorio local.") from error
        finally:
            if ruta_temporal and ruta_temporal.exists():
                try:
                    ruta_temporal.unlink()
                except OSError:
                    pass

    def guardar_archivo(self, clave, contenido):
        ruta = self.directorio / clave
        try:
            self.directorio.mkdir(parents=True, exist_ok=True)
            with ruta.open("xb") as archivo:
                archivo.write(contenido)
            return str(ruta)
        except FileExistsError as error:
            raise ErrorAlmacenamiento("La ubicación ya está ocupada.") from error
        except OSError as error:
            try:
                ruta.unlink(missing_ok=True)
            except OSError:
                pass
            raise ErrorAlmacenamiento("No se pudo guardar el archivo local.") from error

    def leer_archivo(self, ubicacion):
        try:
            return self._ruta_archivo(ubicacion).read_bytes()
        except FileNotFoundError:
            raise
        except OSError as error:
            raise ErrorAlmacenamiento("No se pudo leer el archivo local.") from error

    def eliminar_archivo(self, ubicacion):
        try:
            self._ruta_archivo(ubicacion).unlink(missing_ok=True)
        except OSError as error:
            raise ErrorAlmacenamiento("No se pudo retirar el archivo local.") from error

    def _ruta_archivo(self, ubicacion):
        ruta = Path(ubicacion).resolve()
        if ruta.parent != self.directorio or ruta == self.ruta_estado:
            raise FileNotFoundError
        return ruta


class ErrorDeSupabase(ErrorAlmacenamiento):
    def __init__(self, codigo):
        super().__init__(f"Supabase rechazó la solicitud (HTTP {codigo}).")
        self.codigo = codigo


class AlmacenamientoSupabase(Almacenamiento):
    RUTA_ESTADO = "/rest/v1/repositorio_estado?id=eq.1"

    def __init__(self, url, clave, bucket):
        self.url = url.rstrip("/")
        self._clave = clave
        self.bucket = quote(bucket, safe="")
        self._revision = None

    def cargar_estado(self):
        filas = self._consultar_json(f"{self.RUTA_ESTADO}&select=revision,estado")
        if not filas:
            raise ErrorAlmacenamiento("Falta la fila inicial. Ejecute el SQL de configuración en Supabase.")
        self._revision = filas[0]["revision"]
        return filas[0]["estado"]

    def guardar_estado(self, estado):
        revision_nueva = str(uuid4())
        revision_anterior = self._revision
        filtro = f"{self.RUTA_ESTADO}&revision=eq.{revision_anterior}&select=revision"
        try:
            filas = self._consultar_json(
                filtro, metodo="PATCH", datos={"revision": revision_nueva, "estado": estado},
                preferencia="return=representation",
            )
        except GuardadoIncierto as error:
            try:
                self.cargar_estado()
            except ErrorAlmacenamiento:
                raise error from None
            if self._revision != revision_nueva:
                self._revision = revision_anterior
                raise
            return
        if not filas:
            raise ConflictoGuardado("Otra instancia actualizó los datos. Vuelva a intentar.")
        self._revision = filas[0]["revision"]

    def guardar_archivo(self, clave, contenido):
        ruta = f"/storage/v1/object/{self.bucket}/{quote(clave, safe='')}"
        self._solicitar(
            ruta, "POST", contenido, {"Content-Type": "application/octet-stream", "x-upsert": "false"}
        )
        return clave

    def leer_archivo(self, ubicacion):
        ruta = f"/storage/v1/object/authenticated/{self.bucket}/{quote(ubicacion, safe='')}"
        try:
            return self._solicitar(ruta)
        except ErrorDeSupabase as error:
            if error.codigo == 404:
                raise FileNotFoundError from error
            raise

    def eliminar_archivo(self, ubicacion):
        self._consultar_json(
            f"/storage/v1/object/{self.bucket}", metodo="DELETE", datos={"prefixes": [ubicacion]}
        )

    def _consultar_json(self, ruta, metodo="GET", datos=None, preferencia=None):
        cabeceras = {"Accept": "application/json"}
        cuerpo = None
        if datos is not None:
            cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
            cabeceras["Content-Type"] = "application/json"
        if preferencia:
            cabeceras["Prefer"] = preferencia
        respuesta = self._solicitar(ruta, metodo, cuerpo, cabeceras)
        try:
            return json.loads(respuesta)
        except ValueError as error:
            if metodo == "PATCH":
                raise GuardadoIncierto("No se pudo confirmar la respuesta de Supabase.") from error
            raise ErrorAlmacenamiento("Supabase devolvió una respuesta inesperada.") from error

    def _solicitar(self, ruta, metodo="GET", cuerpo=None, cabeceras=None):
        solicitud = Request(
            f"{self.url}{ruta}", data=cuerpo, method=metodo,
            headers={"apikey": self._clave, **(cabeceras or {})},
        )
        try:
            with urlopen(solicitud, timeout=15) as respuesta:
                return respuesta.read()
        except HTTPError as error:
            codigo = error.code
            error.close()
            if metodo == "PATCH" and (codigo >= 500 or codigo == 408):
                raise GuardadoIncierto("Supabase no confirmó el guardado.") from error
            raise ErrorDeSupabase(codigo) from error
        except (URLError, OSError, HTTPException) as error:
            if metodo == "PATCH":
                raise GuardadoIncierto("Se perdió la conexión durante el guardado.") from error
            raise ErrorAlmacenamiento("No se pudo conectar con Supabase.") from error


def almacenamiento_desde_entorno(directorio_subidas=None):
    url = environ.get("SUPABASE_URL", "").strip()
    clave = environ.get("SUPABASE_SECRET_KEY", "").strip()
    bucket = environ.get("SUPABASE_BUCKET", "materiales").strip()
    if not url and not clave:
        return AlmacenamientoLocal(directorio_subidas)
    if not url.startswith("https://") or not clave.startswith("sb_secret_") or not bucket:
        raise ErrorAlmacenamiento("Configure SUPABASE_URL, SUPABASE_SECRET_KEY y un bucket válido.")
    return AlmacenamientoSupabase(url, clave, bucket)
