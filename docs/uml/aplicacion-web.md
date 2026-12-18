# Diagrama de clases de la aplicación web y la persistencia

`ManejadorWeb` procesa las solicitudes HTTP. `AplicacionWeb` coordina los cambios del dominio y guarda el estado y los adjuntos mediante `Almacenamiento`.

```mermaid
classDiagram
    class BaseHTTPRequestHandler {
        <<biblioteca-estándar>>
    }

    class ManejadorWeb {
        +do_GET()
        +do_POST()
    }

    class VistasWeb {
        +inicio(usuario, mensaje) str
        +busqueda(usuario, valores, resultados) str
        +panel(usuario, mensaje, seccion) str
    }

    class AplicacionWeb {
        -_sesiones
        +registrar_estudiante(datos)
        +iniciar_sesion(usuario_id, contrasena)
        +publicar_recurso(estudiante, datos, archivo)
        +descargar_recurso(usuario, recurso_id)
        +moderar_recurso(administrador, recurso_id, motivo)
    }

    class RepositorioAcademico

    class EstadoRepositorio["estado_repositorio.py"] {
        <<módulo>>
        +capturar_estado(repositorio)$
        +restaurar_repositorio(estado, sesiones_activas)$
    }

    class Almacenamiento {
        <<abstract>>
        +cargar_estado()*
        +guardar_estado(estado)*
        +guardar_archivo(clave, contenido)*
        +leer_archivo(ubicacion)*
        +eliminar_archivo(ubicacion)*
    }

    class AlmacenamientoLocal
    class AlmacenamientoSupabase

    BaseHTTPRequestHandler <|-- ManejadorWeb
    ManejadorWeb --> "1" AplicacionWeb : ejecuta casos de uso
    ManejadorWeb ..> VistasWeb : genera respuestas HTML
    ManejadorWeb ..> RepositorioAcademico : consulta el catálogo
    VistasWeb --> "1" RepositorioAcademico : consulta datos
    AplicacionWeb --> "1" RepositorioAcademico : coordina cambios
    AplicacionWeb --> "1" Almacenamiento : guarda y recupera datos
    AplicacionWeb ..> EstadoRepositorio : convierte el estado
    EstadoRepositorio ..> RepositorioAcademico : captura y reconstruye
    Almacenamiento <|-- AlmacenamientoLocal
    Almacenamiento <|-- AlmacenamientoSupabase
```

- `AlmacenamientoLocal` guarda el estado en JSON y los adjuntos en el sistema de archivos.
- `AlmacenamientoSupabase` guarda el estado en Postgres y los adjuntos en un bucket privado de Supabase Storage.

[Diagrama de clases del dominio](dominio.md)
