# Green Software Engineering - Medición de Emisiones Zunii

Proyecto desarrollado para la Solemne III de Ingeniería de Software que mide el consumo energético y la huella de carbono (CO2eq) de los procesos de la tienda Zunii, visualizando los resultados en un dashboard interactivo.

## Tecnologías utilizadas
* Python
* CodeCarbon
* Streamlit
* Plotly
* Pandas

## Estructura del proyecto
* `medicion_zunii.py`: Script de ejecución y medición de emisiones con CodeCarbon.
* `dashboard_green.py`: Dashboard interactivo desarrollado en Streamlit y Plotly.
* `emissions.csv`: Registro de métricas energéticas y emisiones generadas.
* `Informe_Solemne_III_Zunii.pdf`: Documentación e informe técnico del proyecto.
* `requirements.txt`: Dependencias necesarias para ejecutar el proyecto.

## Cómo ejecutarlo localmente

1. Instalar las dependencias:

    pip install -r requirements.txt

2. Ejecutar la medición de emisiones:

    python medicion_zunii.py

3. Abrir el dashboard interactivo:

    streamlit run dashboard_green.py