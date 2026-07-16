
# Concurso de Limpieza — versión web

Esta versión tiene dos espacios:

- `/` — ranking público; cualquiera con el enlace puede verlo.
- `/admin` — panel privado; requiere usuario y contraseña.

## Probar en tu computadora

1. Abre una terminal dentro de esta carpeta.
2. Instala las dependencias:

```powershell
python -m pip install -r requirements.txt
```

3. Ejecuta:

```powershell
python app.py
```

4. Abre en el navegador:

```text
http://127.0.0.1:5000
```

El acceso inicial de prueba es:

```text
Usuario: admin
Contraseña: cambiar123
```

Cambia esas credenciales antes de publicar.

## Colocar el logo

Copia tu logo PNG a:

```text
static/logo.png
```

## Publicarlo con Render y obtener un enlace

1. Crea una cuenta de GitHub.
2. Crea un repositorio nuevo.
3. Sube todos los archivos de esta carpeta al repositorio.
4. En Render, selecciona `New` → `Blueprint`.
5. Conecta el repositorio. Render leerá `render.yaml`.
6. Crea estas variables privadas cuando Render las solicite:

```text
ADMIN_USER = tu_usuario
ADMIN_PASSWORD = una_contraseña_segura
```

7. Cuando termine el despliegue, Render mostrará un enlace parecido a:

```text
https://concurso-limpieza.onrender.com
```

Comparte únicamente el enlace principal. No compartas la contraseña administrativa.

## Importante

La versión web usa una base de datos distinta de los archivos JSON del programa
de escritorio. Para evitar datos desincronizados, administra los puntos desde el
panel web una vez que empieces a usar el enlace público.
