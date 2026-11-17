# Repositorio Web Académico - UNSCH

Avance 3 del proyecto final de **Programación Orientada a Objetos (IS-282)**. El sistema modela un repositorio académico donde estudiantes de Ingeniería de Sistemas pueden publicar, buscar y descargar materiales de curso.

## Alcance de este avance

La entrega es una aplicación web local y sencilla, construida para evidenciar funcionalidad y conceptos esenciales de POO:

- Clases y objetos: `Usuario`, `Curso`, `Recurso` y `RepositorioAcademico`.
- Encapsulamiento: atributos internos y propiedades de solo lectura.
- Herencia simple: `Estudiante` y `Administrador` heredan de `Usuario` mediante `super()`.
- Sobrescritura: cada tipo de usuario informa su propio rol.
- Reglas iniciales: correo institucional, usuarios activos, formatos permitidos y límite de 20 MB.
- Publicación y búsqueda básica de recursos en memoria.
- Web local con registro, inicio de sesión y paneles distintos por rol.
- Perfiles, periodos académicos, categorías y tipos de recurso.
- Filtros por palabra clave, curso, periodo y tipo de material.
- Moderación: un administrador puede ocultar un recurso y notificar a su autor.
- Contraseñas protegidas con hash PBKDF2 y sal aleatoria.
- Carga y descarga local real de archivos permitidos, sin dependencias externas.

Los datos se guardan en memoria y se reinician cuando se detiene el servidor. La siguiente etapa será incorporar persistencia con JSON y calificaciones.

## Estructura

```text
.
├── docs/                     # Alcance y plan del avance
├── src/repositorio_academico/ # Clases del dominio
├── tests/                    # Pruebas automatizadas
├── main.py                   # Servidor de la web local
└── README.md
```

## Requisitos

- Python 3.10 o superior.
- No se requieren dependencias externas.

## Ejecución

Desde la carpeta raíz del proyecto:

```bash
python3 main.py
```

Después abra [http://127.0.0.1:8000](http://127.0.0.1:8000) en el navegador. Para detener el servidor, presione `Ctrl+C` en la terminal.

Al iniciar, el sistema registra el curso `IS-282` y una cuenta administrativa de demostración:

```text
Identificador: ADM001
Contraseña: clave-admin
```

Primero puede registrar un estudiante y después iniciar sesión con el identificador mostrado durante el registro. Los archivos que se suban se almacenan localmente en `uploads/`, carpeta que Git ignora.

## Puntos de POO demostrables

- **Encapsulamiento:** contraseñas y colecciones internas se exponen mediante métodos y propiedades controladas.
- **Herencia y polimorfismo:** `Estudiante` y `Administrador` extienden `Usuario` y redefinen su rol.
- **Composición:** cada `Recurso` contiene un `ArchivoAdjunto`; un `Estudiante` puede tener un `Perfil`.
- **Asociación:** recursos con cursos, periodos, categorías, tipos y acciones de moderación.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

## Equipo

Reemplacen los espacios antes de la entrega final:

| Integrante | Responsabilidad inicial |
| --- | --- |
| Integrante 1 | Modelo de usuarios y autenticación |
| Integrante 2 | Recursos, cursos y reglas de publicación |
| Integrante 3 | Pruebas, documentación e integración |

## Próximos pasos

1. Guardar usuarios y recursos en archivos JSON.
2. Incorporar calificaciones y reportes de recursos.
3. Completar las relaciones UML y las operaciones de administración.
4. Incorporar una interfaz web más completa y responsive.
