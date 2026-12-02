# Exportaciones y configuración para pipelines de datos

Aunque `get_excel()` funciona sin pasar ningún parámetro extra, **la configuración de exportación define el contrato de datos** que entra a tu pipeline (nombres de columnas, tipos, selección múltiple, manejo de versiones del formulario y filtros).

Cambiar un solo parámetro puede alterar la estructura del `.xlsx` y romper transformaciones aguas abajo (`pandas`, SQL, Power BI, etc.).

---

## 1. Cómo funciona `get_excel()` por debajo

Cuando llamás a `client.get_excel(asset_uid, path=..., setting_name=..., **overrides)`:

1. Consulta las configuraciones guardadas en `/api/v2/assets/{asset_uid}/export-settings/`.
2. Si ya existe una con `name == setting_name`, reutiliza su `uid`.
3. Si no existe, la crea combinando los valores por defecto con `**overrides`.
4. Hace un **único `GET` síncrono** a `/api/v2/assets/{asset_uid}/export-settings/{setting_uid}/data/?format=xlsx` y guarda el archivo en streaming.

> **Importante**: si ya existe un `export-setting` con ese `setting_name`, KoboToolbox mantiene su configuración guardada (los `**overrides` no la sobrescriben). Si necesitás cambiar el esquema en un pipeline, versioná el nombre: por ejemplo, pasá de `setting_name="pipeline_v1"` a `setting_name="pipeline_v2"`.

---

## 2. Valores por defecto

```python
{
    "type": "xls",
    "fields_from_all_versions": True,
    "group_sep": "/",
    "hierarchy_in_labels": False,
    "lang": "_xml",
    "multiple_select": "summary",
    "flatten": False,
    "xls_types_as_text": False,
    "include_media_url": False,
    "fields": [],
    "query": {},
}
```

---

## 3. Qué hace cada parámetro y su impacto en un pipeline

### `lang` (por defecto: `"_xml"`)
Controla **cómo se nombran las columnas y los valores de respuestas categóricas**.

- `"_xml"` *(recomendado para pipelines)*: usa los nombres internos (`name`) definidos en el XLSForm. Son estables, sin espacios ni tildes, y **no cambian** si alguien edita el texto visible de una pregunta en KoboToolbox.
- Nombre de idioma (ej. `"English"`, `"Español (es)"`, `"_default"`): usa las etiquetas visibles para humanos. Útil para reportes directos, pero **frágil para código** porque cualquier ajuste de redacción renombra columnas.

### `fields_from_all_versions` (por defecto: `True`)
- `True`: incluye preguntas que existieron en versiones anteriores del formulario aunque luego hayan sido eliminadas o renombradas. Evita perder datos históricos en encuestas que evolucionan en campo.
- `False`: exporta únicamente los campos de la versión actualmente desplegada.

### `group_sep` (por defecto: `"/"`)
Separador usado para los nombres de columnas dentro de grupos del XLSForm (por ejemplo, `demografia/edad`).
- Si tus herramientas aguas abajo tienen problemas con `/`, usá `"_"` o `"."` (ej. `group_sep="_"` → `demografia_edad`).

### `hierarchy_in_labels` (por defecto: `False`)
- `False`: deja la etiqueta de la pregunta sin prefijar los nombres de los grupos padre cuando se usan etiquetas de idioma.
- `True`: antepone la jerarquía completa del grupo a cada columna (útil si hay preguntas con la misma etiqueta en distintos grupos).

### `multiple_select` (por defecto: `"summary"`)
Define cómo Kobo exporta preguntas de selección múltiple (`select_multiple`):

| Valor | Resultado en el Excel | Cuándo usarlo |
| :--- | :--- | :--- |
| `"summary"` | Una sola columna con las opciones elegidas separadas por espacio (ej. `"opcion_a opcion_c"`). | Esquema compacto y número fijo de columnas. |
| `"details"` | Una columna binaria (`0`/`1`) por cada opción posible (ej. `pregunta/opcion_a`, `pregunta/opcion_b`). | Ideal para análisis estadístico, modelos o dashboards sin parsear strings. |
| `"both"` | Incluye tanto la columna resumen como las columnas binarias `0`/`1`. | Máxima compatibilidad si distintos consumidores necesitan ambos formatos. |

### `flatten` (por defecto: `False`)
Controla si las estructuras de grupos repetitivos (*repeat groups*) se aplanan o se mantienen en hojas separadas del `.xlsx`.
- Con `flatten=False`, cada *repeat group* se exporta en su propia pestaña vinculada por `_index` / `_parent_index`, lo que suele ser más limpio para modelado relacional.

### `xls_types_as_text` (por defecto: `False`)
- `False`: Excel intenta preservar tipos numéricos y fechas.
- `True`: exporta **todos los valores como texto**. Muy recomendable si tenés identificadores con ceros a la izquierda (DNI, códigos postales, teléfonos) que Excel podría corromper al convertirlos en número.

### `include_media_url` (por defecto: `False`)
- `True`: agrega columnas con la URL directa de descarga para cada archivo adjunto (fotos, audios, firmas).

### `fields` (por defecto: `[]`)
Lista de nombres de campos a exportar (ej. `fields=["_id", "_submission_time", "edad", "region"]`).
- Vacío (`[]`) exporta todas las columnas.
- Especificar `fields` explícitamente reduce el tamaño del archivo y protege el pipeline frente a columnas nuevas inesperadas.

### `query` (por defecto: `{}`)
Filtro estilo MongoDB ejecutado en el servidor de Kobo antes de generar el archivo:

```python
saved = client.get_excel(
    uid,
    path="outputs/aprobados_2025.xlsx",
    setting_name="aprobados_2025",
    query={
        "$and": [
            {"_submission_time": {"$gte": "2025-01-01"}},
            {"_validation_status.uid": "validation_status_approved"},
        ]
    },
)
```

---

## 4. Ejemplo recomendado para un pipeline

```python
from kobo import KoboClient

client = KoboClient(api_token="<tu_token>", base_url="https://eu.kobotoolbox.org")

saved = client.get_excel(
    asset_uid="atXzmELZmQgQkWD4cAnumv",
    path="data/encuesta.xlsx",
    setting_name="pipeline_v1",
    lang="_xml",
    fields_from_all_versions=True,
    group_sep="_",
    multiple_select="details",
    xls_types_as_text=True,
)
print("Descargado en:", saved)
```
