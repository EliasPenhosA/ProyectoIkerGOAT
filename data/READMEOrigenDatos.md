# En este README se especifican las fuentes de datos empleadas, si son reales o sintéticas y qué les hicimos para adaptarlas al proyecto

1. Fecundidad_TEFA_NAC_2023_EV.csv (REAL) sacada de https://www.gob.mx/conapo/documentos/tasa-especifica-de-fecundidad-adolescente-por-municipio-2023

¿Qué tiene? La Tasa Específica de Fecundidad Adolescente (TEFA) por Municipio a nivel nacional

2. datos_por_estado.csv (REAL) sacada de https://www.gob.mx/conapo/documentos/tasa-especifica-de-fecundidad-adolescente-por-municipio-2023

¿Qué tiene? Registros de nacimientos con mamás de edades 10-19 a nivel nacional

3. imm_dp2_2015.csv (REAL) sacada de https://www.datos.gob.mx/dataset/indices_marginacion/resource/d65dbd44-2fad-4344-bfc2-45152067a14d

¿Qué tiene? Las condiciones socioeconómicas de cada municipio para determinar su prioridad de atención.

4. diccionarioConapo.csv (SINTÉTICA) creada para explicar las abreviaturas de la fuente 3 y facilitar operación del agente

5. cnct2026.csv (REAL) sacada de https://www.datos.gob.mx/dataset/catalogo_centros_trabajo_sep

¿Qué tiene? es un directorio oficial de los centros de trabajo del Sistema Educativo Nacional, incluyendo escuelas públicas y privadas. En nuestro proyecto sirve para identificar en qué escuelas podríamos implementar intervenciones después de seleccionar un municipio

6. infoEscuelas.csv (REAL) sacada de https://www.datos.gob.mx/dataset/registro_alumnado_personal_docente_educacion_basica_media_superior_formato_911

¿Qué tiene? info. de cada escuela en cuanto a personal, alumnos por género y cantidad y maestros (en tecnología, laboratorios, etc..)

7. servicios_amigables.csv (REAL, procesada) sacada de https://www.gob.mx/salud/cnegssr/es/articulos/servicios-amigables?idiom=es&

¿Qué tiene? Es un pdf con un directorio de servicios amigables para adolescentes por estado que pasamos a csv con pdfplummer

8. NacNinias10a14.csv (REAL) sacada de https://www.datos.gob.mx/dataset/salud_sexual_reproductiva/resource/de19b50f-e1ad-4bad-90db-a4098ae6c19e

¿Qué tiene? La TEFA que descargamos anteriormente contempla adolescentes de 15 a 19 años. Esta fuente complementa ese grupo y permite atender uno de los objetivos centrales de la ENAPEA: erradicar el embarazo infantil.

9, 10 y 11. Guia-replicadores2025.pdf, guiaMetodENAPEA.pdf, Informe_ENAPEA2024.pdf  (REALES) sacadas de https://paress2030.org/wp-content/uploads/2025/10/Guia-replicadores2025.pdf?utm_source=chatgpt.com, https://mexico.unfpa.org/sites/default/files/pub-pdf/guia_metodologica_para_la_implementacion_territorial_de_la_estrategia_nacional_para_la_prevencion_del_embarazo_en_adolescentes.pdf, https://www.gob.mx/conapo/documentos/informe-ejecutivo-del-grupo-interinstitucional-para-la-prevencion-del-embarazo-en-adolescentes-gipea-2024 respectivamente

¿Qué tiene? Info. de México Vivo y ENAPEA sobre cómo focalizar municipios actualmente y un reporte anual de la ENAPEA. Para México Vivo tiene la guía para jóvenes, escuelas y municipios en torno al programa Paress

12. mexico_vivo_programas.csv (Sintético) Resumen hecho por ChatGPT 6 Luna sobre cada programa de Fundación México Vivo, una descripción y su ubicación en la página web

13, 14. recursosFalsosFundacion.csv, contactosFalsosFundacion.csv (SINTÉTICOS) creados con los scripts en la carpeta Scripts crean situaciones ficticias de inventarios de la fundación y contactos falsos de escuelas (basadas en nombre a las de la SEP) pero con direcciones falsas creadas en el script para evitar que mande mail a escuelas reales.

15. parametrosProgramasFalsos.csv (SINTÉTICA) creada con Scripts/GenParametrosFalsos.py (valores fijos, sin azar)

¿Qué tiene? Parámetros operativos por programa que México Vivo no publica: costo por escuela, por alumno y viáticos, escuelas por facilitador y por mes, horas y kits por escuela, niveles que atiende, cupo de alumnos y aval requerido. Solo para Generación Viva, PARESS y Hablemos de Sexo y Amor (los mismos valores del escenario sintético del proyecto anterior). El Experto los compara contra un escenario de recursosFalsosFundacion.csv (variable ESCENARIO_RECURSOS, por defecto el 1); los demás programas quedan como INFORMACIÓN NO DISPONIBLE.

Nota: el Experto usa como historial la bitácora que escribe el Contactador (bitacora_contactos.jsonl, no se sube a git) para no repetir un programa en el mismo municipio antes de 12 meses.
