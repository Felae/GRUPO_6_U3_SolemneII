"""
api_client.py
-------------
Módulo encargado de la comunicación con la API REST pública de datos.gob.cl
(plataforma CKAN del Gobierno de Chile).

Toda la información se obtiene mediante peticiones HTTP GET al endpoint
`datastore_search`, que devuelve los registros en formato JSON.

Conjunto de datos utilizado:
    "Establecimientos de Salud" - Ministerio de Salud (DEIS)
    https://datos.gob.cl/dataset/establecimientos-de-salud-vigentes
"""

import json

import requests

# --- Configuración de la API -------------------------------------------------
URL_BASE = "https://datos.gob.cl/api/3/action"
ENDPOINT_DATASTORE = f"{URL_BASE}/datastore_search"
ENDPOINT_PAQUETE = f"{URL_BASE}/package_show"

# Identificadores del conjunto de datos en datos.gob.cl
ID_PAQUETE = "establecimientos-de-salud-vigentes"
ID_RECURSO = "2c44d782-3365-44e3-aefb-2c8b8363a1bc"

TAMANO_PAGINA = 1000   # registros por petición (paginación)
TIEMPO_ESPERA = 30     # segundos antes de cancelar una petición
CABECERAS = {"User-Agent": "Solemne2-DataViz-Python/1.0 (proyecto academico)"}


class ErrorAPI(Exception):
    """Error personalizado cuando la API no responde o responde con error."""


def _get(url: str, parametros: dict) -> dict:
    """
    Realiza una petición GET y devuelve el contenido 'result' del JSON.

    Lanza ErrorAPI si hay problemas de red, si el código HTTP no es 200,
    si la respuesta no es un JSON válido o si la API informa success = False.
    """
    try:
        respuesta = requests.get(url, params=parametros, headers=CABECERAS,
                                 timeout=TIEMPO_ESPERA)
    except requests.exceptions.RequestException as error:
        raise ErrorAPI(f"No fue posible conectarse a datos.gob.cl: {error}") from error

    if respuesta.status_code != 200:
        raise ErrorAPI(f"La API respondió con código HTTP {respuesta.status_code}.")

    try:
        contenido = json.loads(respuesta.text)
    except json.JSONDecodeError as error:
        raise ErrorAPI("La respuesta de la API no es un JSON válido.") from error

    if not contenido.get("success", False):
        raise ErrorAPI(f"La API informó un error: {contenido.get('error')}")

    resultado = contenido.get("result")
    if not isinstance(resultado, dict):
        raise ErrorAPI("La API respondio sin un objeto 'result' valido.")
    return resultado


def obtener_metadatos() -> dict:
    """
    Consulta los metadatos del conjunto de datos (título, institución,
    frecuencia de actualización y fecha de última modificación).
    """
    resultado = _get(ENDPOINT_PAQUETE, {"id": ID_PAQUETE})
    return {
        "titulo": resultado.get("title"),
        "institucion": (resultado.get("organization") or {}).get("title"),
        "autor_email": resultado.get("author_email"),
        "licencia": resultado.get("license_title"),
        "frecuencia": resultado.get("frequency"),
        "ultima_modificacion": resultado.get("metadata_modified"),
        "descripcion": resultado.get("notes"),
    }


def obtener_registros(progreso=None) -> tuple[list[dict], list[dict]]:
    """
    Descarga TODOS los registros del recurso usando paginación
    (parámetros `limit` y `offset`).

    Parámetros
    ----------
    progreso : función opcional f(descargados, total) para informar avance.

    Devuelve
    --------
    (registros, campos): lista de diccionarios con los datos y lista con la
    definición de campos que entrega la API.
    """
    registros: list[dict] = []
    campos: list[dict] = []
    offset = 0
    total = None

    while total is None or offset < total:
        parametros = {"resource_id": ID_RECURSO, "limit": TAMANO_PAGINA, "offset": offset}
        resultado = _get(ENDPOINT_DATASTORE, parametros)

        if total is None:
            total = resultado.get("total", 0)
            campos = resultado.get("fields", [])

        pagina = resultado.get("records", [])
        if not pagina:
            # No presentar un conjunto nacional incompleto como si fuera total.
            raise ErrorAPI(
                f"La API entregó una página vacía tras {len(registros)} "
                f"de {total} registros. No se pueden mostrar resultados parciales."
            )
        registros.extend(pagina)
        offset += len(pagina)

        if progreso is not None:
            progreso(len(registros), total)

    if total is None or len(registros) != total:
        raise ErrorAPI(
            f"Descarga incompleta: recibidos {len(registros)} de {total} registros."
        )
    return registros, campos


if __name__ == "__main__":
    # Prueba rápida desde la terminal:  python api_client.py
    meta = obtener_metadatos()
    print(json.dumps(meta, indent=2, ensure_ascii=False)[:600])
    datos, definicion = obtener_registros(lambda n, t: print(f"  {n}/{t} registros"))
    print(f"Registros descargados: {len(datos)} | Campos: {len(definicion)}")
