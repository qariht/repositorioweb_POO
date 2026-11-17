"""Filtro reutilizable para encontrar recursos publicados."""


class FiltroBusqueda:
    def __init__(self, palabras_clave="", codigo_curso="", codigo_periodo="", tipo_recurso=""):
        self.palabras_clave = palabras_clave.strip().lower()
        self.codigo_curso = codigo_curso.strip().upper()
        self.codigo_periodo = codigo_periodo.strip().upper()
        self.tipo_recurso = tipo_recurso.strip().lower()

    def aplicar(self, recursos):
        resultados = []
        for recurso in recursos:
            if not recurso.visible:
                continue
            texto = f"{recurso.titulo} {recurso.descripcion}".lower()
            if self.palabras_clave and self.palabras_clave not in texto:
                continue
            if self.codigo_curso and recurso.curso.codigo != self.codigo_curso:
                continue
            if self.codigo_periodo:
                if not recurso.periodo_academico or recurso.periodo_academico.codigo != self.codigo_periodo:
                    continue
            if self.tipo_recurso:
                nombre_tipo = recurso.tipo_recurso.nombre if recurso.tipo_recurso else recurso.tipo_aporte
                if nombre_tipo.lower() != self.tipo_recurso:
                    continue
            resultados.append(recurso)
        return resultados

    def limpiar(self):
        self.palabras_clave = ""
        self.codigo_curso = ""
        self.codigo_periodo = ""
        self.tipo_recurso = ""
