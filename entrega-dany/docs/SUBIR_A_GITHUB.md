# Entrega de Dany · Persistencia y archivos

La meta es registrar una cuenta de estudiante, publicar un PDF, reiniciar la web y volver a descargar el mismo PDF con esa cuenta. El paquete incluye un modo local y una conexión al proyecto de Supabase del equipo.

## 1. Qariht invita a Dany desde GitHub

1. Abre el repositorio del equipo en el navegador de tu Mac.
2. Entra en **Settings → Collaborators → Add people**. Busca el usuario de GitHub de Dany y envía la invitación.
3. Pasa a Dany el ZIP **entrega-dany.zip**. Dany debe aceptar la invitación con la misma cuenta que usará en GitHub Desktop.

[Repositorio del equipo](https://github.com/qariht/repositorioweb_POO) · [Ayuda para invitar colaboradores](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository)

## 2. Dany clona el repositorio y copia los archivos en Windows

1. Instala GitHub Desktop e inicia sesión con tu cuenta. Si todavía te falta Python, instala Python 3.10 o posterior y verifica con `py --version` en PowerShell.
2. En GitHub Desktop, elige **File → Clone repository → URL**. Pega `https://github.com/qariht/repositorioweb_POO.git`, elige una carpeta de tu equipo y pulsa **Clone**.
3. Con la rama `main` seleccionada, pulsa **Fetch origin**. Si aparece **Pull origin**, púlsalo. Luego elige **Current branch → New branch**, escribe `codex/dany-persistencia` y pulsa **Create branch**.
4. En el Explorador de archivos, haz clic derecho sobre **entrega-dany.zip** y elige **Extraer todo**. Abre la carpeta extraída y copia su contenido, incluidas las carpetas `docs`, `src`, `supabase` y `tests`.
5. En GitHub Desktop, abre **Repository → Show in Explorer**. Pega los archivos en esa carpeta, donde está `main.py`, y acepta **Reemplazar los archivos en el destino** si Windows lo pide. En la pestaña **Changes** aparecerán los archivos del avance. El ZIP se comparte directamente con el equipo y sus archivos se incorporan conservando sus rutas.

[GitHub Desktop](https://desktop.github.com/) · [Descargar Python para Windows](https://www.python.org/downloads/windows/) · [Clonar un repositorio](https://docs.github.com/en/desktop/adding-and-cloning-repositories/cloning-and-forking-repositories-from-github-desktop?platform=windows)

## 3. Dany comprueba el avance en su PC

En el Explorador de archivos, abre la carpeta del repositorio. Escribe `powershell` en la barra de direcciones y presiona **Enter** para abrir la terminal ahí.

```powershell
py -3 -m unittest discover -s tests -v
py -3 main.py
```

1. Con el servidor encendido, abre [la web local](http://127.0.0.1:8000). Registra un estudiante con un código de prueba y un correo de prueba del dominio `@unsch.edu.pe`. Anota su identificador, que tendrá la forma `EST-<código>`.
2. Inicia sesión y publica un PDF de muestra desde **Mi panel**. Selecciona **Reporte** como tipo e **IS-282** como curso.
3. En PowerShell presiona **Ctrl+C**, vuelve a ejecutar `py -3 main.py` e inicia sesión con la misma cuenta. Busca y descarga el PDF.
4. Comprueba también que la web rechaza un correo de otro dominio, un archivo con extensión incompatible y una descarga sin sesión. Conserva los resultados para el PR.

Para detener el servidor, presiona **Ctrl+C**. El modo local guarda datos en `data/repositorio.json` y archivos en `uploads/`. Para revisar este mismo código en una Mac, usa `python3` en lugar de `py -3`.

## 4. Dany configura el proyecto gratuito de Supabase

1. Entra al panel de Supabase con tu correo. Crea un proyecto en una organización del proyecto académico y elige **Free**. Puedes invitar a tus compañeros en **Team** dentro de los ajustes de la organización.
2. En el proyecto, abre **SQL Editor → New query**. Copia el contenido completo de `supabase/migrations/001_repositorio_estado.sql`, pégalo en el editor y pulsa **Run**. El script crea la tabla y reserva su acceso para el servidor.
3. En **Storage → New bucket**, crea el bucket `materiales` dejando apagado **Public bucket**. Si configuras un límite en el bucket, usa 25 MB para dejar margen sobre los 20 MiB que valida Python.
4. En **Connect** copia el **Project URL**, que tiene la forma `https://<proyecto>.supabase.co`. En **Project Settings → API Keys** obtén una **Secret key** cuyo prefijo sea `sb_secret_`. Usa una contraseña de al menos 12 caracteres para el administrador de esta demo.
5. Abre PowerShell en la carpeta del repositorio. Ejecuta estas líneas y responde a cada aviso. Los dos valores privados se escriben con entrada oculta y quedan como variables de esa sesión de PowerShell.

```powershell
$env:SUPABASE_URL = Read-Host 'URL del proyecto'
$env:SUPABASE_BUCKET = 'materiales'
$env:SUPABASE_SECRET_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Clave secreta de Supabase' -AsSecureString)).Password
$env:REPOSITORIO_CLAVE_ADMIN = [System.Net.NetworkCredential]::new('', (Read-Host 'Contraseña del administrador' -AsSecureString)).Password
py -3 main.py
```

6. Repite la prueba de registro, PDF y reinicio **en esa misma ventana**. Crea una cuenta de prueba en este modo, que usa la base y los archivos del proyecto de Supabase. Comprueba que el PDF aparece en **Storage → materiales**. El identificador administrativo es `ADM001` y su contraseña se configura al crear esa cuenta.
7. Guarda las claves fuera del repositorio. En GitHub se suben el código, el SQL y la documentación. En **Changes** deben aparecer únicamente los archivos del paquete.

[Panel de Supabase](https://supabase.com/dashboard) · [Claves de Supabase](https://supabase.com/docs/guides/getting-started/api-keys) · [Crear buckets](https://supabase.com/docs/guides/storage/buckets/creating-buckets)

Qariht puede usar estos comandos para arrancar el mismo modo en **Terminal de Mac con zsh**.

```zsh
read -r 'SUPABASE_URL?URL del proyecto '
read -rs 'SUPABASE_SECRET_KEY?Clave secreta de Supabase '
print
read -rs 'REPOSITORIO_CLAVE_ADMIN?Contraseña del administrador '
print
export SUPABASE_URL SUPABASE_SECRET_KEY REPOSITORIO_CLAVE_ADMIN
export SUPABASE_BUCKET=materiales
python3 main.py
```

Durante este avance, usen una instancia de la web por proyecto de Supabase. El modo remoto conserva una copia del estado en memoria mientras la aplicación está abierta.

## 5. Dany sube su rama y abre el pull request

1. En GitHub Desktop, abre **File → Options → Git** y revisa el nombre y el correo. El correo debe estar asociado a tu propia cuenta de GitHub para que el commit se vea en tu perfil.
2. En **Changes**, verifica que la rama sea `codex/dany-persistencia`. En **Summary** escribe `feat: guarda cuentas y archivos con Supabase` y pulsa **Commit to codex/dany-persistencia**.
3. Pulsa **Publish branch** para enviar la rama a GitHub. Si la rama ya existe en GitHub, el botón dice **Push origin**.
4. Abre **Preview Pull Request** o **Create Pull Request**, según el botón que muestre GitHub Desktop. En el navegador verifica **base** `main` y **compare** `codex/dany-persistencia`. Describe qué configuraste, qué pruebas hiciste, qué resultado obtuviste y el apoyo de Codex en el código. Luego pulsa **Create pull request** y comparte el enlace con Qariht.
5. Qariht abre el PR en el navegador de su Mac, revisa **Files changed** y las pruebas registradas por Dany. Tras comprobarlas, puede usar **Create a merge commit** para conservar el commit de Dany en el historial de `main`.

[Registrar y revisar cambios](https://docs.github.com/en/desktop/making-changes-in-a-branch/committing-and-reviewing-changes-to-your-project-in-github-desktop?platform=windows) · [Abrir un pull request desde GitHub Desktop](https://docs.github.com/en/desktop/working-with-your-remote-repository-on-github-or-github-enterprise/creating-an-issue-or-pull-request-from-github-desktop)

## Qué explicar en la exposición

`ArchivoAdjunto` aplica el formato y el tamaño permitido. `Almacenamiento` define las operaciones que necesita la aplicación y `AlmacenamientoLocal` y `AlmacenamientoSupabase` las implementan de forma distinta. `estado_repositorio.py` reconstruye los vínculos entre recursos, usuarios y cursos usando sus identificadores. Las contraseñas se verifican a partir de sus hashes y cada inicio de sesión genera un token temporal en memoria.
