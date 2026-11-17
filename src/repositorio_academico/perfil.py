"""Información de presentación de un estudiante."""


class Perfil:
    def __init__(self, perfil_id, estudiante, nombres, apellidos, biografia=""):
        self.perfil_id = perfil_id
        self.estudiante = estudiante
        self.nombres = nombres.strip()
        self.apellidos = apellidos.strip()
        self.biografia = biografia.strip()
        estudiante.asignar_perfil(self)

    def actualizar_informacion(self, nombres=None, apellidos=None, biografia=None):
        if nombres is not None:
            if not nombres.strip():
                return False
            self.nombres = nombres.strip()
        if apellidos is not None:
            if not apellidos.strip():
                return False
            self.apellidos = apellidos.strip()
        if biografia is not None:
            self.biografia = biografia.strip()
        return True

    def ver_perfil(self):
        return {
            "perfil_id": self.perfil_id,
            "estudiante": self.estudiante.codigo_estudiante,
            "nombres": self.nombres,
            "apellidos": self.apellidos,
            "biografia": self.biografia,
        }
