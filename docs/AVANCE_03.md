# Avance 3 - Dany: organización académica, moderación y web local

## Aporte integrado

Este avance incorpora y adapta las ideas del aporte de DANY a la arquitectura ya existente. No se copiaron los archivos literalmente porque dependían de un paquete `app` y de un almacenamiento global ajeno al proyecto; en su lugar, las nuevas clases se conectan a `RepositorioAcademico`.

## Nuevas clases

| Clase | Responsabilidad |
| --- | --- |
| `ArchivoAdjunto` | Valida extensión y tamaño lógico del archivo. |
| `Perfil` | Guarda la información de presentación del estudiante. |
| `PeriodoAcademico` | Agrupa materiales por ciclo, por ejemplo `2026-II`. |
| `TipoRecurso` | Define extensiones permitidas por tipo de aporte. |
| `Categoria` | Agrupa recursos como apuntes, prácticas o exámenes. |
| `FiltroBusqueda` | Busca por texto, curso, periodo y tipo. |
| `AccionModeracion` | Oculta recursos y notifica a su autor. |

## Cambios principales

- Las contraseñas ahora se protegen con PBKDF2, sal aleatoria y comparación segura.
- Cada recurso puede pertenecer a un periodo, tener un tipo y recibir categorías.
- El administrador puede crear categorías y moderar recursos desde una web local sencilla.
- La búsqueda incorpora filtros por curso, periodo y tipo de recurso.
- La web permite subir y descargar realmente archivos permitidos en el equipo local.
- Se añadieron pruebas para perfiles, filtros, categorías, moderación y restricciones de carga.

## Evidencia de POO para la evaluación

- **Herencia:** `Estudiante` y `Administrador` derivan de `Usuario` y usan `super()`.
- **Polimorfismo:** `obtener_rol()` tiene una implementación según el tipo de usuario.
- **Encapsulamiento:** contraseña, sesión, notificaciones y colecciones se gestionan con atributos internos y propiedades.
- **Composición:** `Recurso` contiene a `ArchivoAdjunto`; `Estudiante` se compone con `Perfil`.
- **Asociación:** categorías, tipos, periodos, cursos y moderaciones se relacionan con los recursos.
- **Extra:** archivos reales, restricciones de carga, credenciales protegidas y notificaciones de moderación.

## Demostración sugerida

1. Ejecutar `python3 main.py` y abrir `http://127.0.0.1:8000`.
2. Registrar un estudiante y publicar un recurso `.py` en el curso `IS-282`.
3. Buscar por periodo `2026-II` y tipo `Código`, luego descargar el archivo con la sesión iniciada.
4. Iniciar sesión como `ADM001` con clave `clave-admin`.
5. Moderar el recurso por identificador y mostrar que deja de ser visible.

## Límite actual

Los datos siguen siendo temporales: se reinician al cerrar el programa. La siguiente mejora recomendada es persistir usuarios, cursos y recursos en archivos JSON.
