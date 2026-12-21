# Red de Establecimientos de Salud de Chile

**Solemne II – Taller de Programación II | Universidad San Sebastián**

Ingeniería Civil Industrial · Grupo 6 · Unidad 3 · Semana 13 · 2026

## Integrantes

- Anne Navarro Marín
- Cristian Peña Garrido
- Félix Horta Barrera
- Francesca Ibarra Valderrama

## Objetivo

Desarrollar un dashboard interactivo en Python para analizar la distribución de los establecimientos de salud de Chile según región, comuna, sistema de salud, tipo de establecimiento, complejidad y disponibilidad de servicios de urgencia.

## Acceso a la aplicación

[Dashboard en Streamlit](https://grupo6-salud-chile-uss.streamlit.app/)

El dashboard puede utilizarse desde el navegador. La aplicación web y el repositorio GitHub son de acceso público y no requieren autenticación. Solo se necesita una conexión a internet.

## Fuente de datos y metodología

- Fuente oficial: [Establecimientos de Salud – Ministerio de Salud, DEIS](https://datos.gob.cl/dataset/establecimientos-de-salud-vigentes/resource/2c44d782-3365-44e3-aefb-2c8b8363a1bc).
- API REST: `https://datos.gob.cl/api/3/action/datastore_search`.
- Identificador del recurso: `2c44d782-3365-44e3-aefb-2c8b8363a1bc`.
- Obtención mediante solicitudes HTTP GET, respuestas JSON y paginación de 1.000 registros.
- Procesamiento con Pandas: limpieza, normalización de categorías, tratamiento de valores faltantes y cálculo de indicadores.
- Tecnologías: Python, requests, json, pandas, matplotlib y Streamlit.

## Funcionalidades

| Sección | Descripción |
| --- | --- |
| Panorama | Indicadores y gráficos de distribución. |
| Mapa | Visualización de establecimientos con coordenadas válidas. |
| Comparar | Comparación de regiones y composición por sistema de salud. |
| Evolución | Distribución según año de inicio de funcionamiento informado. |
| Explorar datos | Tabla interactiva y descarga de datos filtrados en CSV. |
| Calidad de datos | Análisis de valores faltantes e inconsistencias del conjunto original. |
| Acerca de | Objetivo, fuente, tecnologías y equipo. |

Los filtros permiten seleccionar estado, región, comuna, sistema, tipo, complejidad, urgencia y nombre. La comparación entre dos regiones utiliza el filtro de estado; la sección de calidad analiza los datos originales sin filtros.

## Estructura del repositorio

| Archivo | Función |
| --- | --- |
| `app.py` | Interfaz de usuario y dashboard. |
| `api_client.py` | Consumo y paginación de la API REST. |
| `procesamiento.py` | Limpieza, transformación y análisis de datos. |
| `graficos.py` | Funciones de visualización. |
| `requirements.txt` | Dependencias de ejecución. |
| `verificar_antes_entrega.py` | Comprobación de la API con una muestra real. |
| `generar_resumen_real.py` | Resumen reproducible del conjunto completo en JSON. |
| `tests/` | Pruebas automatizadas de procesamiento, API y aplicación. |

## Instalación y ejecución local

Requisitos: Python 3, acceso a Internet y una copia del repositorio. Desde una terminal abierta en la carpeta del proyecto:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Abrir `http://localhost:8501` en el navegador.

## Validación

```powershell
python -m pip install pytest
python verificar_antes_entrega.py
python generar_resumen_real.py
python -m pytest -q tests
```

Verificaciones realizadas por el equipo antes de la entrega:

- Conexión HTTP GET y lectura JSON de la API oficial: correctas.
- Consulta completa: 5.887 registros y 34 columnas de origen.
- Pruebas automatizadas locales (21-12-2026): **9 aprobadas de 9**, en 4,37 segundos.
- Revisión manual de las siete secciones, filtrado regional y exportación CSV.
- Despliegue en Streamlit y visualización del panorama nacional: comprobados.

## Resultados y limitaciones

En la revisión del 21-12-2026, la aplicación mostró 5.449 establecimientos vigentes: 3.091 públicos, 2.206 privados, 784 con urgencia y registros en 344 comunas. Las cifras pueden cambiar con las actualizaciones de la fuente y los filtros utilizados.

El conjunto presenta datos faltantes, especialmente en fecha de inicio, teléfono y coordenadas. Los registros sin coordenadas válidas no aparecen en el mapa y el análisis temporal solo considera fechas informadas. El número de establecimientos no mide por sí solo la cobertura, la capacidad ni la calidad de atención.

La información se refiere a establecimientos de salud, no a fichas clínicas ni datos de pacientes.
