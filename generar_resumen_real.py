"""Genera evidencia reproducible del conjunto completo de datos de la API oficial.
Ejecutar desde la carpeta del proyecto: python generar_resumen_real.py
No descarga datos personales de pacientes: solo registros de establecimientos.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import api_client as api
import procesamiento as proc


def main() -> int:
    print('SOLEMNE II | Validación con datos reales de establecimientos')
    print('Fuente:', api.ENDPOINT_DATASTORE)
    print('ID recurso:', api.ID_RECURSO)
    try:
        registros, campos = api.obtener_registros()
        if not registros:
            raise ValueError('La API devolvió cero establecimientos')
        crudo = proc.construir_dataframe(registros)
        df = proc.limpiar_datos(crudo)
        vigente = df[df['estado'] == 'Vigente'].copy()
        if vigente.empty:
            raise ValueError('No se identificaron establecimientos vigentes')
        k = proc.indicadores(vigente)
        por_region = proc.conteo_por(vigente, 'region')
        por_tipo = proc.conteo_por(vigente, 'tipo')
        resumen = {
            'consulta_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'fuente': api.ENDPOINT_DATASTORE,
            'recurso': api.ID_RECURSO,
            'registros_totales': len(crudo),
            'columnas_totales': len(crudo.columns),
            'registros_vigentes': len(vigente),
            'porcentaje_vigente': round(100*len(vigente)/len(crudo), 2),
            'publicos': k['publicos'], 'porcentaje_publico': round(k['pct_publico'], 2),
            'privados': k['privados'],
            'porcentaje_privado': round(100*k['privados']/len(vigente), 2),
            'con_urgencia': k['con_urgencia'],
            'porcentaje_urgencia': round(k['pct_urgencia'], 2),
            'alta_complejidad': k['alta'],
            'porcentaje_alta_complejidad': round(100*k['alta']/len(vigente), 2),
            'comunas_con_registros': k['comunas'],
            'region_mayor_cantidad': str(por_region.idxmax()),
            'region_mayor_cantidad_num': int(por_region.max()),
            'region_mayor_porcentaje': round(100*por_region.max()/len(vigente), 2),
            'tipo_mayor_cantidad': str(por_tipo.idxmax()),
            'tipo_mayor_cantidad_num': int(por_tipo.max()),
        }
        carpeta = Path('evidencias')
        carpeta.mkdir(exist_ok=True)
        destino = carpeta/'resumen_datos_reales.json'
        destino.write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding='utf-8')
        print(json.dumps(resumen, indent=2, ensure_ascii=False))
        print('VALIDACIÓN COMPLETADA. Evidencia guardada en', destino)
        return 0
    except (api.ErrorAPI, ValueError, KeyError, TypeError, ImportError) as exc:
        print('VALIDACIÓN NO COMPLETADA:', type(exc).__name__, exc, file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
