"""Agrupación de recursos académicos."""


class Categoria:
    def __init__(self, categoria_id, nombre, descripcion=""):
        self.categoria_id = categoria_id
        self.nombre = nombre.strip()
        self.descripcion = descripcion.strip()
        self._recursos = []

    @property
    def recursos(self):
        return tuple(self._recursos)

    def agregar_recurso(self, recurso):
        if recurso not in self._recursos:
            self._recursos.append(recurso)
            recurso.agregar_categoria(self)
            return True
        return False

    def quitar_recurso(self, recurso):
        if recurso in self._recursos:
            self._recursos.remove(recurso)
            recurso.quitar_categoria(self)
            return True
        return False
