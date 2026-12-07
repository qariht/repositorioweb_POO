"""Periodo académico que organiza los recursos del repositorio."""


class PeriodoAcademico:
    """Agrupa los materiales dentro de un intervalo de fechas."""
    def __init__(self, codigo, fecha_inicio, fecha_fin):
        """Prepara el estado inicial de PeriodoAcademico y conserva sus datos dentro del objeto."""
        self._codigo = codigo.strip().upper()
        self._fecha_inicio = fecha_inicio
        self._fecha_fin = fecha_fin

    def es_valido(self):
        """Comprueba que el periodo tenga código y que las fechas estén ordenadas."""
        return bool(self._codigo) and self._fecha_inicio <= self._fecha_fin

    def esta_activo_en(self, fecha):
        """Comprueba si una fecha se encuentra dentro del periodo, incluidos sus extremos."""
        return self._fecha_inicio <= fecha <= self._fecha_fin


    @property
    def codigo(self):
        """Consulta codigo sin permitir su reemplazo directo."""
        return self._codigo

    @property
    def fecha_inicio(self):
        """Consulta fecha inicio sin permitir su reemplazo directo."""
        return self._fecha_inicio

    @property
    def fecha_fin(self):
        """Consulta fecha fin sin permitir su reemplazo directo."""
        return self._fecha_fin
