# Diagramas de clases del dominio

Los diagramas recogen los atributos, operaciones y relaciones principales del [modelo en Python](../../src/repositorio_academico/).

## Cuentas y perfiles

```mermaid
classDiagram
    class Usuario {
        -_usuario_id
        -_nombre_completo
        -_correo
        -__contrasena_hash
        -_activo
        -_sesion_iniciada
        +autenticar(contrasena) bool
        +cerrar_sesion()
        +obtener_rol() str
        +recibir_notificacion(mensaje)
    }

    class Estudiante {
        -_codigo_estudiante
        -_semestre
        +asignar_perfil(perfil)
        +registrar_recurso(recurso)
        +obtener_rol() str
    }

    class Administrador {
        -_codigo_administrador
        +bloquear_usuario(usuario)
        +obtener_rol() str
    }

    class Perfil {
        -_perfil_id
        -_nombres
        -_apellidos
        -_biografia
        +actualizar_informacion(nombres, apellidos, biografia)
        +ver_perfil() dict
    }

    class Recurso

    Usuario <|-- Estudiante
    Usuario <|-- Administrador
    Estudiante "1" *-- "0..1" Perfil : perfil
    Estudiante "1" -- "0..*" Recurso : autoría
```

## Recursos, catálogo y moderación

```mermaid
classDiagram
    class Recurso {
        -_recurso_id
        -_titulo
        -_descripcion
        -_tipo_aporte
        -_publicado
        +puede_publicarse() bool
        +publicar() bool
        +ocultar()
    }

    class ArchivoAdjunto {
        -_nombre_archivo
        -_tamanio_mb
        -_ruta_archivo
        +validar_formato() bool
        +validar_tamanio() bool
        +asignar_ruta(ruta_archivo)
    }

    class Curso {
        -_codigo
        -_nombre
        -_activo
        +desactivar()
    }

    class PeriodoAcademico {
        -_codigo
        -_fecha_inicio
        -_fecha_fin
        +es_valido() bool
        +esta_activo_en(fecha) bool
    }

    class TipoRecurso {
        -_tipo_id
        -_nombre
        -_extensiones_permitidas
        +permite_extension(extension) bool
    }

    class Categoria {
        -_categoria_id
        -_nombre
        -_descripcion
        +agregar_recurso(recurso)
        +quitar_recurso(recurso)
    }

    class AccionModeracion {
        -_accion_id
        -_motivo
        -_fecha
        -_registrada
        +registrar() bool
    }

    class FiltroBusqueda {
        -_palabras_clave
        -_codigo_curso
        -_codigo_periodo
        -_tipo_recurso
        +aplicar(recursos) list
        +limpiar()
    }

    class RepositorioAcademico {
        -_nombre
        -_usuarios
        -_cursos
        -_periodos_academicos
        -_tipos_recurso
        -_categorias
        -_acciones_moderacion
        +registrar_usuario(usuario) bool
        +registrar_curso(curso) bool
        +publicar_recurso(recurso) bool
        +buscar_recurso(recurso_id)
        +filtrar_recursos(filtro) list
        +registrar_accion_moderacion(accion) bool
    }

    class Administrador

    Recurso "1" *-- "1" ArchivoAdjunto : adjunto
    Recurso "0..*" --> "1" Curso : curso
    Recurso "0..*" --> "0..1" PeriodoAcademico : periodo
    Recurso "0..*" --> "0..1" TipoRecurso : tipo
    Recurso "0..*" -- "0..*" Categoria : clasificación
    AccionModeracion "0..*" --> "1" Administrador : responsable
    AccionModeracion "0..*" --> "1" Recurso : recurso moderado
    RepositorioAcademico --> "0..*" Recurso : recursos
    RepositorioAcademico ..> FiltroBusqueda : delega la búsqueda
    FiltroBusqueda ..> Recurso : aplica criterios
```

El periodo y el tipo son opcionales en el constructor de `Recurso`. El formulario web exige ambos al publicar.
