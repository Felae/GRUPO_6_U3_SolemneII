"""Comprobación reproducible con la API oficial (requiere Internet)."""
import sys

import api_client as api
import procesamiento as pr


def main():
    print("Solemne II | Comprobación de API REST pública")
    print("Fuente:", api.ENDPOINT_DATASTORE)
    print("Recurso:", api.ID_RECURSO)
    try:
        # Verificar formato real sin descargar todos los datos; la app descarga todo.
        respuesta = api._get(api.ENDPOINT_DATASTORE, {
            "resource_id": api.ID_RECURSO,
            "limit": 10,
            "offset": 0,
        })
        registros = respuesta.get("records", [])
        print("HTTP GET y JSON: OK")
        print("Total que declara el servidor:", respuesta.get("total", "desconocido"))
        print("Registros de muestra:", len(registros))
        if not registros:
            raise ValueError("La API devolvió cero registros de muestra")
        datos = pr.construir_dataframe(registros)
        procesados = pr.limpiar_datos(datos)
        print("Estructura y limpieza: OK")
        print("Columnas procesadas:", len(procesados.columns))
        print("EJEMPLO, 10 registros (no extrapolar):", pr.indicadores(procesados))
        print("Comprobación final: OK")
    except (api.ErrorAPI, ValueError, KeyError, TypeError) as error:
        print("ERROR de verificación:", error)
        print("No presentar la aplicación como verificada hasta corregirlo.")
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
