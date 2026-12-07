"""Presentación HTML del repositorio académico."""

from html import escape

from .usuario import Administrador, Estudiante


class VistasWeb:
    """Compone páginas con los datos del repositorio y el usuario actual."""

    def __init__(self, repositorio, mostrar_clave_demo):
        self._repositorio = repositorio
        self._mostrar_clave_demo = mostrar_clave_demo

    def _layout(self, titulo, cuerpo, usuario=None, mensaje="", *, panel_admin=False):
        """Construye el marco común de la página y escapa los textos insertados en el HTML."""
        navegacion = '<a href="/">Inicio</a><a href="/buscar">Buscar</a>'
        if usuario:
            navegacion += '<a href="/panel">Mi panel</a><a href="/salir">Cerrar sesión</a>'
        else:
            navegacion += '<a href="/login">Iniciar sesión</a><a href="/registro">Registrarse</a>'
        aviso = f'<p class="aviso">{escape(mensaje)}</p>' if mensaje else ""
        if panel_admin:
            pagina = cuerpo.replace("<!-- aviso -->", aviso)
        else:
            pagina = f'<header><div class="header-inner"><a class="brand" href="/"><img src="https://upload.wikimedia.org/wikipedia/commons/8/8e/Logo_UNSCH.png" alt="Logo de la Universidad Nacional de San Cristóbal de Huamanga"><span><strong>Repositorio académico</strong><small>Ingeniería de Sistemas · UNSCH</small></span></a><nav aria-label="Navegación principal">{navegacion}</nav></div></header><main>{aviso}{cuerpo}</main><footer>Proyecto académico de Programación Orientada a Objetos · UNSCH</footer>'
        return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)} | Repositorio UNSCH</title><style>

:root {{ color-scheme:light; --wine:#650b20; --wine-dark:#440817; --gold:#cfad68; --ink:#292426; --muted:#786d70; --line:#e9e1df; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#fcfaf8; color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; line-height:1.6; }}
a {{ color:var(--wine); text-underline-offset:4px; }}
header {{ background:var(--wine-dark); border-bottom:3px solid var(--gold); }}
.header-inner {{ width:min(1120px,92%); min-height:94px; margin:auto; display:flex; align-items:center; justify-content:space-between; gap:24px; }}
.brand {{ display:flex; align-items:center; gap:16px; text-decoration:none; color:#fff; }}
.brand img {{ width:84px; height:64px; object-fit:contain; }}
.brand strong {{ display:block; font-size:1.05rem; font-weight:650; letter-spacing:-.02em; }}
.brand small {{ display:block; color:#dccbcf; font-size:.75rem; }}
nav {{ display:flex; flex-wrap:wrap; gap:6px; }}
nav a {{ color:#f1e9eb; text-decoration:none; padding:9px 12px; border-radius:6px; font-size:.88rem; }}
nav a:hover,nav a:focus-visible {{ background:#ffffff12; color:#f3d38e; }}
main {{ width:min(1060px,92%); margin:40px auto 80px; }}
h2,h3 {{ line-height:1.25; letter-spacing:-.025em; }}
h2 {{ color:var(--wine); font-size:1.65rem; }}
h3 {{ font-size:1.1rem; }}
.hero {{ padding:clamp(32px,6vw,72px) 0 44px; border-bottom:1px solid var(--line); }}
.eyebrow {{ font-size:.72rem; text-transform:uppercase; font-weight:750; letter-spacing:.14em; color:var(--wine); }}
.hero h2 {{ font-size:clamp(2.3rem,5vw,3.8rem); font-weight:650; max-width:780px; margin:18px 0; letter-spacing:-.055em; }}
.hero p {{ max-width:600px; color:var(--muted); font-size:1.06rem; }}
.tarjetas {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr)); gap:20px; margin-bottom:28px; }}
.tarjeta,form,.tabla {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:24px; margin-bottom:16px; }}
.tarjeta h3 {{ margin:0 0 10px; color:var(--wine); }}
.tarjeta p {{ margin:8px 0; }}
.stats {{ display:flex; flex-wrap:wrap; gap:clamp(24px,6vw,72px); padding:28px 0; border-bottom:1px solid var(--line); }}
.stats .tarjeta {{ padding:0; margin:0; border:0; background:transparent; }}
.stats .tarjeta h3 {{ font-size:1.55rem; margin:0; font-weight:650; }}
.stats .tarjeta p {{ color:var(--muted); font-size:.82rem; margin:2px 0; }}
.section-heading {{ display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; margin:40px 0 20px; }}
.section-heading h2 {{ margin:0; }}
.section-heading a {{ font-size:.85rem; }}
label {{ display:block; margin:16px 0 6px; font-size:.9rem; font-weight:600; }}
input,select,textarea {{ width:100%; padding:12px 14px; border:1px solid #d9cdcf; border-radius:6px; background:#fff; color:var(--ink); font:inherit; }}
textarea {{ min-height:100px; }}
input:focus,select:focus,textarea:focus {{ outline:3px solid #cfad684d; border-color:var(--wine); }}
button,.boton {{ background:var(--wine); color:#fff; padding:11px 19px; border:1px solid transparent; border-radius:6px; display:inline-block; text-decoration:none; font:inherit; font-size:.9rem; font-weight:600; margin-top:12px; cursor:pointer; }}
button:hover,.boton:hover {{ background:var(--wine-dark); }}
a:focus-visible,button:focus-visible {{ outline:3px solid var(--gold); outline-offset:3px; }}
.aviso {{ background:#fbf4e4; border:1px solid #e6d6af; border-radius:6px; padding:14px; }}
table {{ width:100%; border-collapse:collapse; background:#fff; }}
th,td {{ padding:12px; border-bottom:1px solid var(--line); text-align:left; font-size:.9rem; }}
th {{ background:#f5eeee; color:var(--wine); }}
.etiqueta {{ display:inline-block; background:#f5eeee; color:var(--wine); padding:3px 9px; border-radius:4px; font-size:.75rem; }}
footer {{ border-top:1px solid var(--line); padding:26px; color:var(--muted); text-align:center; font-size:.78rem; }}
@media(max-width:680px) {{ .header-inner {{ flex-direction:column; align-items:flex-start; padding:16px 0; gap:12px; }} .brand img {{ width:65px; height:52px; }} nav {{ gap:0; }} nav a {{ padding:8px; font-size:.83rem; }} main {{ margin-top:16px; }} .hero {{ padding-top:30px; }} .stats {{ gap:25px; }} table {{ display:block; overflow-x:auto; }} }}

.admin-wrapper {{ display:grid; grid-template-columns:240px minmax(0,1fr); grid-template-rows:auto 1fr auto; min-height:100vh; background:#f5f4f3; }}
.admin-sidebar {{ grid-column:1; grid-row:1 / 4; background:#350b16; color:#fff; padding:28px 18px; }}
.admin-brand {{ display:block; color:#fff; text-decoration:none; font-weight:700; padding:0 14px 24px; border-bottom:1px solid #ffffff20; }}
.admin-brand small {{ display:block; color:#cfad68; font-weight:400; margin-top:5px; }}
.admin-account {{ padding:22px 14px; color:#e6d6da; font-size:.83rem; overflow-wrap:anywhere; }}
.admin-sidebar nav {{ display:flex; flex-direction:column; gap:5px; }}
.admin-sidebar nav a {{ display:block; border-radius:7px; padding:12px 14px; }}
.admin-sidebar nav a[aria-current="page"] {{ background:#ffffff16; color:#f0d093; box-shadow:inset 3px 0 #cfad68; }}
.admin-topbar {{ grid-column:2; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; padding:18px 30px; background:#fff; border:0; border-bottom:1px solid var(--line); }}
.admin-topbar a {{ font-size:.85rem; }}
.admin-content {{ grid-column:2; min-width:0; width:auto; margin:0; padding:30px; }}
.admin-breadcrumb {{ color:var(--muted); font-size:.8rem; margin:0 0 12px; }}
.admin-content h1 {{ font-size:1.8rem; line-height:1.25; letter-spacing:-.03em; margin:0 0 10px; }}
.admin-intro {{ color:var(--muted); margin:0 0 28px; }}
.admin-footer {{ grid-column:2; text-align:left; padding:20px 30px; background:#fff; }}
.admin-metrics {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:16px; margin-bottom:28px; }}
.admin-metric {{ background:white; border:1px solid var(--line); border-top:3px solid var(--wine); border-radius:8px; padding:20px; text-decoration:none; }}
.admin-metric strong {{ display:block; font-size:1.9rem; color:var(--wine); }}
.admin-metric span {{ color:var(--muted); font-size:.85rem; }}
.admin-table {{ overflow-x:auto; background:#fff; border:1px solid var(--line); border-radius:9px; margin-bottom:24px; }}
.admin-table table {{ min-width:540px; }} .admin-table caption {{ text-align:left; font-weight:600; padding:18px 12px; }}
.admin-columns {{ display:grid; grid-template-columns:minmax(0,1fr) minmax(260px,.8fr); gap:24px; }}
.admin-content form {{ margin:0 0 24px; }} .admin-content h2 {{ font-size:1.15rem; }}
.admin-menu {{ display:none; margin:0; background:var(--wine); color:white; }}
button:disabled {{ opacity:.5; cursor:not-allowed; }}
.admin-skip {{ position:absolute; left:12px; top:-80px; background:#fff; padding:10px; z-index:10; }} .admin-skip:focus {{ top:12px; }}
@media(max-width:900px) {{ .admin-wrapper {{ grid-template-columns:190px minmax(0,1fr); }} .admin-columns {{ grid-template-columns:1fr; }} .admin-content {{ padding:22px; }} }}
@media(max-width:680px) {{ .admin-wrapper {{ display:flex; flex-direction:column; }} .admin-topbar {{ order:0; padding:16px; }} .admin-sidebar {{ order:1; padding:18px; }} .admin-sidebar[hidden] {{ display:none; }} .admin-content {{ order:2; padding:22px 16px; }} .admin-footer {{ order:3; }} .admin-menu {{ display:inline-block; }} .admin-table table {{ display:table; }} }}
</style></head><body>{pagina}</body></html>"""

    def inicio(self, usuario, mensaje):
        """Muestra los recursos visibles más recientes y las cifras actuales del repositorio."""
        recursos = [recurso for recurso in self._repositorio.recursos if recurso.visible]
        lista = "".join(self._tarjeta_recurso(recurso, usuario) for recurso in recursos[-4:]) or "<p>Aún no hay recursos publicados.</p>"
        cuerpo = f"""
<section class="hero"><h2>Repositorio academico general</h2><p>Materiales compartidos de estudiantes de la UNSCH.</p><a class="boton" href="/buscar">Explorar recursos →</a></section>
<section class="tarjetas stats" aria-label="Resumen del repositorio"><div class="tarjeta"><h3>{len(self._repositorio.usuarios)}</h3><p>Usuarios registrados</p></div><div class="tarjeta"><h3>{len(recursos)}</h3><p>Recursos visibles</p></div><div class="tarjeta"><h3>{len(self._repositorio.categorias)}</h3><p>Categorías</p></div></section>
<div class="section-heading"><h2>Últimos recursos</h2><a href="/buscar">Ver todos los recursos →</a></div><section class="tarjetas">{lista}</section>"""
        return self._layout("Inicio", cuerpo, usuario, mensaje)

    def registro(self, usuario, mensaje):
        """Presenta el formulario de datos del estudiante; la validación final ocurre en el servidor."""
        cuerpo = """<h2>Registro de estudiante</h2><form method="post" action="/registro">
<label>Código de estudiante</label><input name="codigo" required>
<label>Nombres</label><input name="nombres" required><label>Apellidos</label><input name="apellidos" required>
<label>Correo institucional</label><input type="email" name="correo" placeholder="nombre@unsch.edu.pe" required>
<label>Contraseña</label><input type="password" name="contrasena" minlength="6" required>
<label>Semestre actual</label><input type="number" name="semestre" min="1" required>
<button>Crear cuenta</button></form>"""
        return self._layout("Registro", cuerpo, usuario, mensaje)

    def login(self, usuario, mensaje):
        """Presenta el inicio de sesión y muestra la ayuda de demostración solo cuando corresponde."""
        ayuda = ""
        if self._mostrar_clave_demo:
            ayuda = "<p><small>Cuenta local de demostración: <b>ADM001</b> / <b>clave-admin</b></small></p>"
        cuerpo = f"""<h2>Inicio de sesión</h2><form method="post" action="/login">
<label>Identificador</label><input name="usuario_id" placeholder="EST-20251001 o ADM001" required>
<label>Contraseña</label><input type="password" name="contrasena" required><button>Ingresar</button>
{ayuda}</form>"""
        return self._layout("Iniciar sesión", cuerpo, usuario, mensaje)

    def busqueda(self, usuario, valores, resultados):
        """Muestra los filtros seleccionados junto con sus resultados."""
        cursos = self._opciones(self._repositorio.cursos, "codigo", "nombre", valores["curso"])
        periodos = self._opciones(self._repositorio.periodos_academicos, "codigo", "codigo", valores["periodo"])
        tipos = self._opciones(self._repositorio.tipos_recurso, "nombre", "nombre", valores["tipo"])
        tarjetas = "".join(self._tarjeta_recurso(recurso, usuario) for recurso in resultados) or "<p>No se encontraron recursos.</p>"
        cuerpo = f"""<h2>Búsqueda de recursos</h2><form method="get" action="/buscar"><label>Palabra clave</label><input name="texto" value="{escape(valores['texto'])}">
<label>Curso</label><select name="curso"><option value="">Todos</option>{cursos}</select><label>Periodo</label><select name="periodo"><option value="">Todos</option>{periodos}</select>
<label>Tipo</label><select name="tipo"><option value="">Todos</option>{tipos}</select><button>Buscar</button></form><section class="tarjetas">{tarjetas}</section>"""
        return self._layout("Buscar", cuerpo, usuario)

    def panel(self, usuario, mensaje, seccion):
        """Selecciona el panel según el rol del usuario autenticado."""
        if isinstance(usuario, Estudiante):
            return self._pagina_panel_estudiante(usuario, mensaje)
        if isinstance(usuario, Administrador):
            return self._pagina_panel_administrador(usuario, mensaje, seccion)
        return self.error("Esta cuenta no tiene un panel habilitado.")

    def _pagina_panel_estudiante(self, estudiante, mensaje):
        """Muestra el perfil, las notificaciones y el formulario para publicar materiales."""
        cursos = self._opciones(self._repositorio.cursos, "codigo", "nombre")
        periodos = self._opciones(self._repositorio.periodos_academicos, "codigo", "codigo")
        tipos = self._opciones(self._repositorio.tipos_recurso, "nombre", "nombre")
        categorias = self._opciones(self._repositorio.categorias, "nombre", "nombre")
        perfil = estudiante.perfil.ver_perfil() if estudiante.perfil else {"nombres": estudiante.nombre_completo, "apellidos": ""}
        recursos = "".join(self._tarjeta_recurso(recurso, estudiante) for recurso in estudiante.recursos_publicados) or "<p>Aún no publicó recursos.</p>"
        notificaciones = "".join(f"<li>{escape(aviso)}</li>" for aviso in estudiante.notificaciones) or "<li>Sin notificaciones.</li>"
        cuerpo = f"""<h2>Panel de estudiante</h2><section class="tarjetas"><div class="tarjeta"><h3>Perfil</h3><p>{escape(perfil['nombres'])} {escape(perfil['apellidos'])}</p><p class="etiqueta">Semestre {estudiante.semestre}</p></div>
<div class="tarjeta"><h3>Notificaciones</h3><ul>{notificaciones}</ul></div></section>
<h3>Publicar recurso</h3><form method="post" action="/publicar" enctype="multipart/form-data"><label>Título</label><input name="titulo" required><label>Descripción</label><textarea name="descripcion" required></textarea>
<label>Curso</label><select name="curso" required>{cursos}</select><label>Periodo</label><select name="periodo" required>{periodos}</select><label>Tipo</label><select name="tipo" required>{tipos}</select>
<label>Categoría</label><select name="categoria"><option value="">Sin categoría</option>{categorias}</select><label>Archivo</label><input type="file" name="archivo" accept=".py,.tex,.pdf,.zip" required>
<p><small>Formatos: .py, .tex, .pdf, .zip. Tamaño máximo: 20 MB.</small></p><button>Publicar</button></form><h3>Mis recursos</h3><section class="tarjetas">{recursos}</section>"""
        return self._layout("Panel de estudiante", cuerpo, estudiante, mensaje)

    def _pagina_panel_administrador(self, administrador, mensaje, seccion):
        """Organiza la presentación administrativa; el servicio conserva las reglas del negocio."""
        # La sección viene de la URL, pero solo se admiten nombres del menú.
        secciones = {"resumen": "Resumen", "usuarios": "Usuarios", "recursos": "Recursos",
                     "categorias": "Categorías", "moderacion": "Moderación"}
        if seccion not in secciones:
            seccion = "resumen"
        repo = self._repositorio
        navegacion = "".join(
            f'<a href="/panel?seccion={clave}"'
            + (' aria-current="page"' if clave == seccion else '')
            + f'>{nombre}</a>' for clave, nombre in secciones.items()
        )
        if seccion == "resumen":
            metricas = (("usuarios", len(repo.usuarios), "Usuarios registrados"),
                        ("recursos", sum(r.visible for r in repo.recursos), "Recursos visibles"),
                        ("categorias", len(repo.categorias), "Categorías"),
                        ("moderacion", len(repo.acciones_moderacion), "Acciones registradas"))
            contenido = '<section class="admin-metrics" aria-label="Resumen del repositorio">' + "".join(
                f'<a class="admin-metric" href="/panel?seccion={clave}"><strong>{cantidad}</strong><span>{texto}</span></a>'
                for clave, cantidad, texto in metricas
            ) + '</section><section class="tarjeta"><h2>Actividad reciente</h2>'
            acciones = repo.acciones_moderacion[-5:]
            contenido += ('<ul>' + ''.join(
                f'<li>{escape(a.recurso.titulo)}: {escape(a.motivo)}</li>' for a in reversed(acciones)
            ) + '</ul>') if acciones else '<p>Aún no se han registrado acciones de moderación.</p>'
            contenido += '</section>'
        elif seccion == "usuarios":
            filas = ''.join(
                f'<tr><td>{escape(u.usuario_id)}</td><td>{escape(u.perfil.nombres + " " + u.perfil.apellidos if isinstance(u, Estudiante) and u.perfil else u.nombre_completo)}</td><td>{escape(u.obtener_rol())}</td><td>{"Activo" if u.activo else "Bloqueado"}</td></tr>'
                for u in repo.usuarios
            )
            contenido = self._tabla_administrativa("Usuarios registrados", ("Identificador", "Nombre", "Rol", "Estado"), filas)
        elif seccion == "recursos":
            filas = ''.join(
                f'<tr><td>{escape(r.titulo)}</td><td>{escape(r.curso.codigo)}</td><td>{escape(r.autor.usuario_id)}</td><td>{"Visible" if r.visible else "Oculto"}</td><td>'
                + (f'<a href="/descargar?id={escape(r.recurso_id)}">Descargar</a>' if r.visible else 'No disponible') + '</td></tr>'
                for r in repo.recursos
            )
            contenido = self._tabla_administrativa("Materiales publicados", ("Título", "Curso", "Autor", "Estado", "Archivo"), filas)
        elif seccion == "categorias":
            filas = ''.join(f'<tr><td>{escape(c.nombre)}</td><td>{escape(c.descripcion)}</td><td>{len(c.recursos)}</td></tr>' for c in repo.categorias)
            contenido = '<div class="admin-columns">' + self._tabla_administrativa("Categorías registradas", ("Nombre", "Descripción", "Recursos"), filas)
            contenido += '<form method="post" action="/categoria"><h2>Nueva categoría</h2><label for="categoria-nombre">Nombre</label><input id="categoria-nombre" name="nombre" required><label for="categoria-descripcion">Descripción</label><input id="categoria-descripcion" name="descripcion"><button>Registrar categoría</button></form></div>'
        else:
            opciones = ''.join(f'<option value="{escape(r.recurso_id)}">{escape(r.recurso_id)} · {escape(r.titulo)}</option>' for r in repo.recursos if r.visible)
            deshabilitado = '' if opciones else ' disabled'
            contenido = '<div class="admin-columns"><form method="post" action="/moderar"><h2>Ocultar recurso</h2><p>El autor recibirá el motivo en sus notificaciones.</p><label for="moderar-recurso">Recurso</label>'
            contenido += f'<select id="moderar-recurso" name="recurso_id" required{deshabilitado}>{opciones or "<option>No hay recursos visibles</option>"}</select><label for="moderar-motivo">Motivo</label><textarea id="moderar-motivo" name="motivo" required></textarea><button{deshabilitado}>Aplicar moderación</button></form>'
            filas = ''.join(f'<tr><td>{escape(a.fecha.strftime("%d/%m/%Y %H:%M"))}</td><td>{escape(a.recurso.titulo)}</td><td>{escape(a.motivo)}</td></tr>' for a in reversed(repo.acciones_moderacion))
            contenido += self._tabla_administrativa("Historial de moderación", ("Fecha", "Recurso", "Motivo"), filas) + '</div>'
        titulo = secciones[seccion]
        cuerpo = f"""<a class="admin-skip" href="#contenido-admin">Ir al contenido</a><div class="admin-wrapper">
<aside class="admin-sidebar" id="menu-admin"><a class="admin-brand" href="/panel">Repositorio UNSCH<small>Administración</small></a><div class="admin-account">{escape(administrador.nombre_completo)}<br>{escape(administrador.usuario_id)}</div><nav aria-label="Secciones de administración">{navegacion}</nav></aside>
<header class="admin-topbar"><button class="admin-menu" type="button" aria-controls="menu-admin" aria-expanded="true" id="alternar-menu">Menú</button><span>Panel de administrador</span><div><a href="/">Ver repositorio</a> · <a href="/salir">Cerrar sesión</a></div></header>
<main class="admin-content" id="contenido-admin"><p class="admin-breadcrumb">Administración / {titulo}</p><h1>{titulo}</h1><p class="admin-intro">Gestiona los materiales y la información del repositorio.</p><!-- aviso -->{contenido}</main>
<footer class="admin-footer">Repositorio académico · UNSCH</footer></div>
<script>const boton = document.getElementById('alternar-menu');
const menu = document.getElementById('menu-admin');
boton.addEventListener('click', () => {{ const oculto = !menu.hidden; menu.hidden = oculto; boton.setAttribute('aria-expanded', String(!oculto)); }});
window.matchMedia('(min-width: 681px)').addEventListener('change', () => {{ menu.hidden = false; boton.setAttribute('aria-expanded', 'true'); }});</script>"""
        return self._layout(titulo, cuerpo, administrador, mensaje, panel_admin=True)

    @staticmethod
    def _tabla_administrativa(titulo, columnas, filas):
        """Presenta datos ya escapados; usa un estado vacío cuando no hay registros."""
        cabeceras = ''.join(f'<th scope="col">{escape(nombre)}</th>' for nombre in columnas)
        if not filas:
            filas = f'<tr><td colspan="{len(columnas)}">No hay registros para mostrar.</td></tr>'
        return f'<div class="admin-table"><table><caption>{escape(titulo)}</caption><thead><tr>{cabeceras}</tr></thead><tbody>{filas}</tbody></table></div>'

    def error(self, mensaje):
        """Presenta un mensaje de error escapado y un enlace para volver al inicio."""
        return self._layout("Error", f"<section class='tarjeta'><h2>Error</h2><p>{escape(mensaje)}</p><a class='boton secundario' href='/'>Volver</a></section>")

    def _tarjeta_recurso(self, recurso, usuario):
        """Muestra la información del material y el enlace de descarga según la sesión."""
        categorias = ", ".join(categoria.nombre for categoria in recurso.categorias) or "Sin categoría"
        enlace_descarga = f'<a class="boton" href="/descargar?id={escape(recurso.recurso_id)}">Descargar</a>' if usuario else '<a class="boton secundario" href="/login">Inicie sesión para descargar</a>'
        return f"""<article class="tarjeta"><h3>{escape(recurso.titulo)}</h3><p>{escape(recurso.descripcion)}</p><p><span class="etiqueta">{escape(recurso.curso.codigo)}</span> <span class="etiqueta">{escape(recurso.tipo_aporte)}</span></p>
<p><small>{escape(recurso.nombre_archivo)} · {recurso.tamanio_mb:.2f} MB · {escape(categorias)}</small></p>{enlace_descarga}</article>"""

    @staticmethod
    def _opciones(objetos, atributo_valor, atributo_texto, seleccionado=""):
        """Construye opciones de selección con sus valores escapados para HTML."""
        opciones = []
        for objeto in objetos:
            valor = str(getattr(objeto, atributo_valor))
            texto = str(getattr(objeto, atributo_texto))
            marca = " selected" if valor.lower() == seleccionado.lower() else ""
            opciones.append(f'<option value="{escape(valor)}"{marca}>{escape(texto)}</option>')
        return "".join(opciones)
