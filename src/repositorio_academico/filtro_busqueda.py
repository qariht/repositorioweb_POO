"""Filtro reutilizable para encontrar recursos publicados."""


class FiltroBusqueda:
    """Agrupa los criterios para consultar los recursos visibles."""
    def __init__(self, palabras_clave="", codigo_curso="", codigo_periodo="", tipo_recurso=""):
        """Prepara el estado inicial de FiltroBusqueda y conserva sus datos dentro del objeto."""
        self._palabras_clave = palabras_clave.strip().lower()
        self._codigo_curso = codigo_curso.strip().upper()
        self._codigo_periodo = codigo_periodo.strip().upper()
        self._tipo_recurso = tipo_recurso.strip().lower()

    def aplicar(self, recursos):
        """Busca coincidencias y descarta los recursos ocultos antes de aplicar los filtros."""
        resultados = []
        for recurso in recursos:
            if not recurso.visible:
                continue
            texto = f"{recurso.titulo} {recurso.descripcion}".lower()
            if self._palabras_clave and self._palabras_clave not in texto:
                continue
            if self._codigo_curso and recurso.curso.codigo != self._codigo_curso:
                continue
            if self._codigo_periodo:
                if not recurso.periodo_academico or recurso.periodo_academico.codigo != self._codigo_periodo:
                    continue
            if self._tipo_recurso:
                nombre_tipo = recurso.tipo_recurso.nombre if recurso.tipo_recurso else recurso.tipo_aporte
                if nombre_tipo.lower() != self._tipo_recurso:
                    continue
            resultados.append(recurso)
        return resultados

    def limpiar(self):
        """Deja vacíos los criterios para volver a buscar sin restricciones."""
        self._palabras_clave = ""
        self._codigo_curso = ""
        self._codigo_periodo = ""
        self._tipo_recurso = ""


    @property
    def palabras_clave(self):
        """Consulta palabras clave sin permitir su reemplazo directo."""
        return self._palabras_clave

    @property
    def codigo_curso(self):
        """Consulta codigo curso sin permitir su reemplazo directo."""
        return self._codigo_curso

    @property
    def codigo_periodo(self):
        """Consulta codigo periodo sin permitir su reemplazo directo."""
        return self._codigo_periodo

    @property
    def tipo_recurso(self):
        """Consulta tipo recurso sin permitir su reemplazo directo."""
        return self._tipo_recurso
