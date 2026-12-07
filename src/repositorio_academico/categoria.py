"""Agrupación de recursos académicos."""


class Categoria:
    """Organiza recursos y mantiene sus asociaciones sin duplicados."""
    def __init__(self, categoria_id, nombre, descripcion=""):
        """Prepara el estado inicial de Categoria y conserva sus datos dentro del objeto."""
        self._categoria_id = categoria_id
        self._nombre = nombre.strip()
        self._descripcion = descripcion.strip()
        self._recursos = []

    @property
    def recursos(self):
        """Devuelve una tupla para consultar la colección sin modificar la lista interna."""
        return tuple(self._recursos)

    def agregar_recurso(self, recurso):
        """Vincula el recurso con la categoría y evita repetir la misma relación."""
        if recurso not in self._recursos:
            self._recursos.append(recurso)
            recurso.agregar_categoria(self)
            return True
        return False

    def quitar_recurso(self, recurso):
        """Retira la relación con el recurso y actualiza el otro extremo del vínculo."""
        if recurso in self._recursos:
            self._recursos.remove(recurso)
            recurso.quitar_categoria(self)
            return True
        return False


    @property
    def categoria_id(self):
        """Consulta categoria id sin permitir su reemplazo directo."""
        return self._categoria_id

    @property
    def nombre(self):
        """Consulta nombre sin permitir su reemplazo directo."""
        return self._nombre

    @property
    def descripcion(self):
        """Consulta descripcion sin permitir su reemplazo directo."""
        return self._descripcion
