"""Información de presentación de un estudiante."""


class Perfil:
    """Reúne los datos de presentación de un estudiante."""
    def __init__(self, perfil_id, estudiante, nombres, apellidos, biografia=""):
        """Prepara el estado inicial de Perfil y conserva sus datos dentro del objeto."""
        self._perfil_id = perfil_id
        self._estudiante = estudiante
        self.nombres = nombres
        self.apellidos = apellidos
        self.biografia = biografia
        estudiante.asignar_perfil(self)

    def actualizar_informacion(self, nombres=None, apellidos=None, biografia=None):
        # Primero revisamos el conjunto completo: un apellido inválido no debe
        # dejar guardado solamente el cambio de nombre.
        """Revisa todos los datos del perfil antes de aplicar cualquiera de los cambios."""
        nuevos_nombres = self.nombres if nombres is None else nombres
        nuevos_apellidos = self.apellidos if apellidos is None else apellidos
        nueva_biografia = self.biografia if biografia is None else biografia
        if not all(isinstance(valor, str) for valor in (
            nuevos_nombres, nuevos_apellidos, nueva_biografia
        )):
            return False
        if not nuevos_nombres.strip() or not nuevos_apellidos.strip():
            return False
        self.nombres = nuevos_nombres
        self.apellidos = nuevos_apellidos
        self.biografia = nueva_biografia
        return True

    def ver_perfil(self):
        """Devuelve un diccionario nuevo con la información de presentación del estudiante."""
        return {
            "perfil_id": self._perfil_id,
            "estudiante": self._estudiante.codigo_estudiante,
            "nombres": self.nombres,
            "apellidos": self.apellidos,
            "biografia": self.biografia,
        }


    @property
    def perfil_id(self):
        """Consulta perfil id sin permitir su reemplazo directo."""
        return self._perfil_id

    @property
    def estudiante(self):
        """Consulta estudiante sin permitir su reemplazo directo."""
        return self._estudiante

    @property
    def nombres(self):
        """Consulta nombres."""
        return self._nombres

    @nombres.setter
    def nombres(self, valor):
        """Valida el nuevo valor antes de modificar el dato anterior."""
        if not isinstance(valor, str):
            raise TypeError("El valor debe ser texto.")
        if not valor.strip():
            raise ValueError("El texto no puede quedar vacío.")
        self._nombres = valor.strip()

    @property
    def apellidos(self):
        """Consulta apellidos."""
        return self._apellidos

    @apellidos.setter
    def apellidos(self, valor):
        """Valida el nuevo valor antes de modificar el dato anterior."""
        if not isinstance(valor, str):
            raise TypeError("El valor debe ser texto.")
        if not valor.strip():
            raise ValueError("El texto no puede quedar vacío.")
        self._apellidos = valor.strip()

    @property
    def biografia(self):
        """Consulta biografia."""
        return self._biografia

    @biografia.setter
    def biografia(self, valor):
        """Valida el nuevo valor antes de modificar el dato anterior."""
        if not isinstance(valor, str):
            raise TypeError("El valor debe ser texto.")
        self._biografia = valor.strip()
