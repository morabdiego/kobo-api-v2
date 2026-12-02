# Documentación de `kobo-api-v2`

`kobo-api-v2` es un cliente **síncrono y minimalista** pensado para ir directo al punto: listar tus encuestas y descargar sus datos en Excel (`.xlsx`) mediante exportación síncrona de la API v2 de KoboToolbox.

## Índice

1. **[Exportaciones y configuración para pipelines](exports.md)** *(lectura recomendada)*
   - Por qué la configuración de exportación es clave en un pipeline de datos.
   - Guía parámetro por parámetro (`lang`, `fields_from_all_versions`, `group_sep`, `multiple_select`, `flatten`, `xls_types_as_text`, `fields`, `query`, etc.).
   - Cómo funciona `get_excel()` por debajo.
2. **[Notebook de ejemplos (`ejemplos.ipynb`)](ejemplos.ipynb)**
   - Recorrido interactivo paso a paso con `get_surveys()`, `get_excel()` y manejo de errores.

---

## Arquitectura del cliente

`KoboClient` usa `requests.Session` con el header `Authorization: Token <api_token>` y soporta cualquier servidor de KoboToolbox:

- **Servidor Global** (por defecto): `https://kf.kobotoolbox.org`
- **Servidor Unión Europea**: `https://eu.kobotoolbox.org`
- **Instancias propias** (*self-hosted*): cualquier URL pasada en `base_url`.

### Métodos públicos

| Método | Endpoint API v2 | Qué hace |
| :--- | :--- | :--- |
| `get_surveys(limit, offset, search)` | `GET /api/v2/assets/?asset_type=survey` | Lista y busca tus formularios para obtener sus `uid`. |
| `get_excel(asset_uid, path, setting_name, **overrides)` | `GET/POST /api/v2/assets/{uid}/export-settings/` + `GET .../data/?format=xlsx` | Asegura la configuración de exportación y descarga el `.xlsx` de forma síncrona. |

### Manejo de errores

Cualquier respuesta HTTP de error (4xx/5xx) lanza `KoboError` (importable directo desde `kobo`):

```python
from kobo import KoboClient, KoboError

client = KoboClient(api_token="<tu_token>", base_url="https://eu.kobotoolbox.org")

try:
    saved = client.get_excel("atXzmELZmQgQkWD4cAnumv", path="outputs/survey.xlsx")
except KoboError as err:
    print(f"Error de la API: {err}")
```
