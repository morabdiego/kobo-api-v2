"""Cliente minimalista para descargar encuestas de la API v2 de KoboToolbox."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import requests


BASE_URL = "https://kf.kobotoolbox.org"

# Configuración por defecto de exportación (usa nombres internos del XLSForm: lang="_xml")
_DEFAULT_EXPORT_SETTINGS: dict[str, Any] = {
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


class KoboError(Exception):
    """Se lanza cuando la API de KoboToolbox devuelve una respuesta de error."""


class KoboClient:
    """Cliente síncrono minimalista para la API v2 de KoboToolbox.

    Parámetros
    ----------
    api_token:
        Token de la API de KoboToolbox (disponible en Account Settings → Security).
    base_url:
        URL base de la instancia de KoboToolbox.
        Por defecto apunta al servidor global ``https://kf.kobotoolbox.org``.
        Para el servidor europeo usar ``https://eu.kobotoolbox.org``.
    """

    def __init__(
        self,
        api_token: str,
        base_url: str = BASE_URL,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Token {api_token}",
                "Accept": "application/json",
            }
        )

    # ------------------------------------------------------------------
    # Helpers internos
    # ------------------------------------------------------------------

    def _url(self, path: str) -> str:
        return f"{self._base}{path}"

    def _raise_for_status(self, response: requests.Response) -> None:
        if not response.ok:
            try:
                detail = response.json()
            except Exception:
                detail = response.text
            raise KoboError(f"HTTP {response.status_code} {response.url}: {detail}")

    def _get(self, path: str, **params: Any) -> Any:
        resp = self._session.get(self._url(path), params=params or None)
        self._raise_for_status(resp)
        return resp.json()

    def _post(self, path: str, payload: dict[str, Any]) -> Any:
        resp = self._session.post(self._url(path), json=payload)
        self._raise_for_status(resp)
        return resp.json()

    def _download(self, url: str, dest_path: str | Path, **params: Any) -> Path:
        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with self._session.get(
            url,
            params=params or None,
            headers={"Accept": "*/*"},
            stream=True,
        ) as resp:
            self._raise_for_status(resp)
            with dest.open("wb") as fh:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        fh.write(chunk)
        return dest.resolve()

    def _get_or_create_export_setting(
        self,
        asset_uid: str,
        name: str,
        **overrides: Any,
    ) -> str:
        results = self._get(f"/api/v2/assets/{asset_uid}/export-settings/").get(
            "results", []
        )
        for setting in results:
            if setting.get("name") == name:
                return setting["uid"]

        payload = {
            "name": name,
            "export_settings": {**_DEFAULT_EXPORT_SETTINGS, **overrides},
        }
        return self._post(f"/api/v2/assets/{asset_uid}/export-settings/", payload)["uid"]

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    def get_surveys(
        self,
        limit: int = 100,
        offset: int = 0,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        """Devuelve una lista de formularios (assets de tipo survey) del usuario autenticado.

        Parámetros
        ----------
        limit:
            Cantidad máxima de resultados por página (máximo de la API: 300).
        offset:
            Desplazamiento para paginación.
        search:
            Consulta opcional de búsqueda de texto libre.

        Retorna
        -------
        list[dict[str, Any]]
            Lista de diccionarios con claves como ``uid``, ``name``,
            ``deployment_status``, ``date_modified``, etc.
        """
        params: dict[str, Any] = {
            "asset_type": "survey",
            "limit": limit,
            "offset": offset,
        }
        if search:
            params["q"] = search
        return self._get("/api/v2/assets/", **params).get("results", [])

    def get_excel(
        self,
        asset_uid: str,
        path: str | Path = "data_survey.xlsx",
        setting_name: str = "python-client",
        **overrides: Any,
    ) -> Path:
        """Descarga los datos de un formulario como archivo Excel (.xlsx) de forma síncrona.

        Asegura que exista una configuración de exportación guardada con el nombre
        ``setting_name`` (creándola con los valores por defecto más ``**overrides`` si
        aún no existe) y descarga directamente el ``.xlsx`` en una única petición HTTP,
        sin tareas asíncronas ni polling.

        Parámetros
        ----------
        asset_uid:
            UID del formulario (asset).
        path:
            Ruta del archivo de destino. Por defecto ``data_survey.xlsx``
            en el directorio de trabajo actual.
        setting_name:
            Nombre de la configuración de exportación reutilizable en KoboToolbox.
            Si ya existe una con ese nombre, se reutiliza tal como está guardada.
        **overrides:
            Parámetros de ``export_settings`` para sobrescribir los valores por defecto
            al crear una nueva configuración (por ejemplo, ``lang``, ``group_sep``,
            ``multiple_select``, ``xls_types_as_text``, ``fields``, ``query``).

        Retorna
        -------
        Path
            Ruta absoluta (:class:`~pathlib.Path`) del archivo guardado.

        Ejemplo
        -------
        >>> saved = client.get_excel("atXzmELZmQgQkWD4cAnumv")
        >>> print(saved)
        /home/user/project/data_survey.xlsx
        """
        setting_uid = self._get_or_create_export_setting(
            asset_uid, name=setting_name, **overrides
        )
        url = self._url(
            f"/api/v2/assets/{asset_uid}/export-settings/{setting_uid}/data/"
        )
        return self._download(url, path, format="xlsx")
