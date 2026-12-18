# Repositorio Web Académico - UNSCH

Proyecto final de **Programación Orientada a Objetos (IS-282)**. El sistema modela un repositorio académico donde estudiantes de Ingeniería de Sistemas pueden publicar, buscar y descargar materiales de curso.

## Alcance de este avance

La entrega es una aplicación web local y sencilla, construida para evidenciar funcionalidad y conceptos esenciales de POO:

- Clases y objetos: `Usuario`, `Curso`, `Recurso` y `RepositorioAcademico`.
- Encapsulamiento: atributos internos y propiedades de solo lectura.
- Herencia simple: `Estudiante` y `Administrador` heredan de `Usuario` mediante `super()`.
- Sobrescritura: cada tipo de usuario informa su propio rol.
- Reglas iniciales: correo institucional, usuarios activos, formatos permitidos y límite de 20 MB.
- Publicación y búsqueda básica de recursos.
- Web local con registro, inicio de sesión y paneles distintos por rol.
- Perfiles, periodos académicos, categorías y tipos de recurso.
- Filtros por palabra clave, curso, periodo y tipo de material.
- Moderación: un administrador puede ocultar un recurso y notificar a su autor.
- Contraseñas protegidas con hash PBKDF2 y sal aleatoria.
- Carga y descarga de archivos permitidos, sin dependencias externas.
- Persistencia en JSON y archivos locales o en Supabase Postgres y Storage.

El modo local guarda los datos en `data/repositorio.json` y los adjuntos en `uploads/`. En el modo Supabase, los datos se guardan en Postgres y los adjuntos en un bucket privado. Después de reiniciar se conservan los datos y cada usuario vuelve a iniciar sesión.

## Estructura

```text
.
├── docs/                     # Alcance y plan del avance
├── src/repositorio_academico/ # Dominio, aplicación, web y persistencia
├── supabase/migrations/      # Configuración inicial de Postgres
├── tests/                    # Pruebas automatizadas
├── main.py                   # Servidor de la web local
└── README.md
```

| Módulo | Responsabilidad |
| --- | --- |
| `web_local.py` | Interpreta rutas, formularios y cookies, y envía las respuestas HTTP. |
| `vistas_web.py` | Compone las páginas y los paneles. |
| `aplicacion_web.py` | Coordina casos de uso como registro, publicación, descarga y moderación. |
| `repositorio.py` | Aplica reglas del catálogo y busca registros por identificador, código o nombre. |
| `almacenamiento.py` | Guarda el estado y los adjuntos en el equipo o en Supabase. |

Las consultas exactas del repositorio usan diccionarios en memoria. La búsqueda por texto todavía recorre los recursos y cada escritura guarda una copia completa del estado. La versión actual está pensada para una instancia de la web por repositorio.

## Diagramas UML

- [Clases del dominio](docs/uml/dominio.md) con las relaciones entre cuentas, recursos, catálogo y moderación.
- [Clases de la aplicación web y persistencia](docs/uml/aplicacion-web.md) con el adaptador HTTP y las implementaciones de almacenamiento.
- [Diseño inicial en PDF](Diagramas%20UML%20-%20Repositorio%20Web.pdf).

## Requisitos

- Python 3.10 o superior.
- No se requieren dependencias externas.

## Ejecución

En la carpeta raíz, usa `python3` en Mac o `py -3` en Windows.

```bash
python3 main.py
```

Después abra [http://127.0.0.1:8000](http://127.0.0.1:8000) en el navegador. Para detener el servidor, presione `Ctrl+C` en la terminal.

El inicio local incluye el curso `IS-282` y una cuenta administrativa de demostración.

```text
Identificador: ADM001
Contraseña: clave-admin
```

Primero puede registrar un estudiante y después iniciar sesión con el identificador mostrado durante el registro.

La guía explica cómo configurar Supabase y subir el avance a GitHub desde Windows o Mac. [Guía de entrega](docs/SUBIR_A_GITHUB.md)

## Puntos de POO demostrables

- **Encapsulamiento:** contraseñas y colecciones internas se exponen mediante métodos y propiedades controladas.
- **Herencia y polimorfismo:** `Estudiante` y `Administrador` extienden `Usuario` y redefinen su rol.
- **Composición:** cada `Recurso` contiene un `ArchivoAdjunto`; un `Estudiante` puede tener un `Perfil`.
- **Asociación:** recursos con cursos, periodos, categorías, tipos y acciones de moderación.
- **Abstracción y polimorfismo:** `Almacenamiento` define las operaciones que usa la web. Las implementaciones local y Supabase resuelven esas operaciones con los servicios que les corresponden.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

## Equipo

| Integrante | Responsabilidad |
| --- | --- |
| Dany | Persistencia, configuración de Supabase y prueba de reinicio |
| Sebastian | Perfil, búsqueda y ficha del recurso |
| Qariht | Valoraciones, reportes, moderación e integración |

## Próximos pasos

1. Completar el perfil, la búsqueda y la ficha del recurso.
2. Incorporar valoraciones y reportes.
3. Preparar el despliegue de la web.
