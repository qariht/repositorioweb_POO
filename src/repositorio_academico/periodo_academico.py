"""Periodo académico que organiza los recursos del repositorio."""


class PeriodoAcademico:
    def __init__(self, codigo, fecha_inicio, fecha_fin):
        self.codigo = codigo.strip().upper()
        self.fecha_inicio = fecha_inicio
        self.fecha_fin = fecha_fin

    def es_valido(self):
        return bool(self.codigo) and self.fecha_inicio <= self.fecha_fin

    def esta_activo_en(self, fecha):
        return self.fecha_inicio <= fecha <= self.fecha_fin
