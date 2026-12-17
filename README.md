# Proyecto IKER GOAT | Fundación México Vivo

**Inteligencia artificial agéntica aplicada a la prevención del embarazo adolescente en México.**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Google ADK](https://img.shields.io/badge/Google-ADK-4285F4)
![Claude](https://img.shields.io/badge/Anthropic-Claude-D97757)
![MCP](https://img.shields.io/badge/Protocol-MCP-purple)
![RAG](https://img.shields.io/badge/Architecture-RAG-green)
![ChromaDB](https://img.shields.io/badge/Database-ChromaDB-orange)
![ODS](https://img.shields.io/badge/ODS-3.7-red)

## Descripción del proyecto

Proyecto IKER GOAT es un sistema multiagente desarrollado para apoyar, en un caso hipotético a ONGs que se dedican a la prevención del embarazo infantil (el caso está basado en Fundación México Vivo en particular) en la identificación, priorización y atención de comunidades escolares mediante sus programas de educación integral en sexualidad. El proyecto se encuentra alineado con el Objetivo de Desarrollo Sostenible 3.7 de las Naciones Unidas y la Estrategia Nacional para la Prevención del Embarazo en Adolescentes (ENAPEA).

El sistema integra inteligencia artificial, fuentes de datos gubernamentales, recuperación de información documental y el ENAPEA para transformar grandes cantidades de información en un sistema multiagéntico que permita a la fundación 
1. Evaluar las comunidades o escuelas que más se benefician del apoyo y cruzarlo con sus inventarios actuales (simulados en el proyecto) y con los esfuerzos gubernamentales existentes para no duplicar esfuerzos
2. Evaluar con los estatutos de la ONG y con los diferentes programas qué es viable o no
3. Investigar la vía definida por la ENAPEA para abordar la situación y contactar a la autoridad para poner en marcha proyectos (Con un HITL para cada contacto enviado)

ODS 3.7: 3.7  Para 2030, garantizar el acceso universal a los servicios de salud sexual y reproductiva, incluidos los de planificación de la familia, información y educación, y la integración de la salud reproductiva en las estrategias y los programas nacionales. (https://www.un.org/sustainabledevelopment/es/health/)

## Problemática

La ENAPEA (Estrategia Nacional para la Prevención del Embarazo en Adolescentes) plantea anualmente rutas con apoyo de las ONGs para poder apoyar a las comunidades marginadas con mayor TEFA (Tasa Específica de Fecundidad Adolescente). Sin embargo, México sigue siendo uno de los países con mayor embarazo adolescente de la OCDE (https://www.milenio.com/ciencia-y-salud/mexico-primer-lugar-en-embarazo-adolescente-de-la-ocde). Es por eso, que creamos este proyecto para evaluar dónde pueden las ONGs apoyar a comunidades que no tienen el apoyo del gobierno y un camino para empezar a apoyar a esas comunidades. 

Este proceso implica responder preguntas como:

- ¿Qué municipios necesitan mayor atención?
- ¿Qué escuelas deberían tener prioridad?
- ¿Qué servicios de salud existen actualmente en cada municipio?
- ¿Qué programa es el más adecuado para cada comunidad?
- ¿Cuenta la Fundación con los recursos necesarios para implementarlo?
- ¿Cuál es el canal de contacto más adecuado?

Analizar toda esta información manualmente puede requerir la consulta de múltiples bases de datos, documentos y criterios operativos.

## Nuestra solución

Desarrollamos un sistema compuesto por tres agentes especializados, capaces de colaborar entre sí para automatizar gran parte de este proceso, sin eliminar la supervisión humana.

El sistema permite:

- Evaluar y priorizar solicitudes de escuelas.
- Identificar municipios con mayor necesidad de intervención.
- Analizar indicadores demográficos, educativos y de marginación.
- Identificar la cobertura gubernamental existente para evitar duplicar esfuerzos.
- Seleccionar programas de acuerdo con las necesidades de la población.
- Evaluar la viabilidad de las intervenciones según los recursos disponibles.
- Consultar documentos institucionales mediante RAG.
- Determinar el canal de comunicación más adecuado.
- Generar correos personalizados y fundamentados en datos.
- Mantener un historial de contactos e intervenciones.
- Solicitar aprobación humana antes de ejecutar acciones de contacto.

## Arquitectura multiagente

El sistema utiliza Google Agent Development Kit (ADK) para coordinar tres agentes con responsabilidades independientes.

```mermaid
flowchart TD
    U[Solicitud del usuario] --> E[Agente Evaluador]
    E --> X[Agente Experto]
    X --> D{Decisión}
    D -->|Rechazado| E
    D -->|Requiere información| F[Revisión humana]
    D -->|Aprobado| C[Agente Contactador]
    C --> H{Aprobación humana}
    H -->|Aprobado| B[Registro del contacto simulado]
    H -->|Rechazado| N[No realizar contacto]
```

### 1. Agente Evaluador

Identifica dónde existe una mayor necesidad de intervención y determina qué municipios y escuelas deberían ser atendidos.

Sus principales funciones son:

- Evaluar solicitudes individuales y múltiples de escuelas.
- Analizar la tasa específica de fecundidad adolescente (TEFA).
- Considerar el grado de marginación municipal.
- Consultar información educativa de la SEP.
- Verificar la cobertura de los Servicios Amigables de la Secretaría de Salud.
- Detectar discrepancias entre los datos declarados por una escuela y los registros oficiales.
- Generar propuestas proactivas de municipios prioritarios.

Las decisiones de prioridad se calculan mediante reglas implementadas en Python, evitando depender exclusivamente del criterio del modelo de lenguaje.

### 2. Agente Experto

Actúa como especialista y auditor de las propuestas generadas por el Evaluador.

Sus principales funciones son:

- Verificar los datos de los candidatos.
- Seleccionar el programa más adecuado de Fundación México Vivo.
- Analizar los requisitos de cada programa.
- Evaluar la disponibilidad de recursos.
- Consultar el historial de intervenciones.
- Diseñar propuestas de intervención viables.
- Aprobar, rechazar o solicitar información adicional.

Cuando una propuesta es rechazada, el Evaluador recibe retroalimentación para corregirla.

### 3. Agente Contactador

Una vez aprobada una propuesta, se encarga de planificar y preparar el primer acercamiento con la institución correspondiente.

Sus principales funciones son:

- Consultar información de las escuelas y municipios.
- Identificar posibles canales de comunicación.
- Determinar si conviene contactar a la dirección escolar, supervisión, jefatura de sector o un servicio de salud.
- Consultar documentación institucional mediante RAG.
- Redactar correos personalizados utilizando información verificable.
- Solicitar aprobación humana.
- Registrar los contactos en una bitácora.

Por seguridad, en está versión los envíos de correo están simulados y no se realizan comunicaciones reales en la versión actual del proyecto.

## Tecnologías utilizadas

| Tecnología | Aplicación dentro del proyecto |
|---|---|
| Python | Lenguaje principal del sistema. |
| Google ADK | Desarrollo y orquestación de los agentes. |
| Anthropic Claude | Modelos de lenguaje utilizados para razonamiento, auditoría y generación de respuestas. |
| LiteLLM | Integración de los modelos de lenguaje con Google ADK. |
| MCP | Exposición e integración de herramientas mediante Model Context Protocol. |
| RAG | Recuperación de información de documentos institucionales. |
| ChromaDB | Almacenamiento y búsqueda vectorial de documentos. |
| Sentence Transformers | Generación local de embeddings multilingües. |
| PyPDF | Extracción de contenido de documentos PDF. |
| Human-in-the-Loop | Aprobación humana de acciones de contacto. |

## RAG y MCP

El proyecto implementa una arquitectura de Retrieval-Augmented Generation (RAG) que permite consultar documentos institucionales y fundamentar las respuestas de los agentes en información recuperada de fuentes específicas.

Los documentos PDF se procesan, dividen en fragmentos y convierten en embeddings mediante el modelo `multilingual-e5-small`. Estos embeddings se almacenan en ChromaDB para realizar búsquedas semánticas.

La herramienta de recuperación documental se expone mediante un servidor MCP, permitiendo que el Contactador la utilice para fundamentar sus decisiones sobre los canales de comunicación.

```mermaid
flowchart LR
    A[Documentos PDF] --> B[Fragmentación]
    B --> C[Embeddings]
    C --> D[ChromaDB]
    D --> E[Servidor MCP]
    E --> F[Agente Contactador]
```

## Fuentes de información

El sistema integra diferentes fuentes de información para fundamentar sus decisiones:

- **CONAPO:** tasas de fecundidad adolescente e indicadores de marginación.
- **SEP:** información de escuelas mediante el formato 911 y el catálogo de centros de trabajo.
- **Secretaría de Salud:** directorio de Servicios Amigables.
- **Fundación México Vivo:** catálogo de programas de educación integral en sexualidad.
- **ENAPEA:** informes y guías metodológicas para la prevención del embarazo adolescente.
- **PARESS:** documentación sobre educación sexual y formación entre pares.

Los contactos, recursos y parámetros operativos simulados se utilizan para demostrar el funcionamiento del sistema sin comprometer información privada ni realizar intervenciones reales.

## Seguridad y confiabilidad

El sistema incorpora mecanismos orientados a reducir errores y mantener el control sobre las acciones de los agentes:

- Reglas deterministas para la toma de decisiones.
- Validación de datos mediante herramientas.
- Límites de responsabilidades para cada agente.
- Mecanismos de detección de prompt injection.
- Restricción de herramientas y presupuesto de ejecución del Experto.
- Aprobación humana antes de ejecutar acciones de contacto.
- Registro de acciones mediante una bitácora.
- Pruebas de integración y seguridad.

El objetivo no es reemplazar la toma de decisiones humana, sino proporcionar información estructurada y recomendaciones fundamentadas para facilitarla.

## Estructura del repositorio

```text
ProyectoIkerGOAT/
│
├── AgentEvaluador/
│   ├── agent.py
│   ├── herramientas.py
│   └── tests/
│
├── AgentExperto/
│   ├── agent.py
│   ├── herramientas.py
│   ├── harness.py
│   ├── seguridad.py
│   └── tests/
│
├── AgentContactador/
│   ├── agent.py
│   └── mcp_contactador/
│       └── server.py
│
├── AgentSistema/
│   └── agent.py
│
├── rag/
│   ├── ingest.py
│   └── rag_core.py
│
├── data_sources/
│   ├── base.py
│   ├── bitacora.py
│   ├── conapo.py
│   ├── fundacion.py
│   ├── salud.py
│   └── sep.py
│
├── data/
├── Scripts/
├── config.py
├── requirements.txt
├── IkerGOATStatement.md
└── README.md
```

## Impacto del proyecto

Proyecto IKER GOAT busca demostrar cómo la inteligencia artificial agéntica puede aplicarse a problemas sociales reales, combinando datos públicos, conocimiento institucional y automatización responsable.

La solución busca reducir la carga operativa de Fundación México Vivo, optimizar la asignación de recursos y facilitar intervenciones basadas en evidencia en comunidades que necesitan acceso a educación integral en sexualidad.

## Equipo de desarrollo

**IKER GOAT**

- Elías Penhos Abadi — Agente Contactador.
- Iker Manuel Aboitiz — Agente Experto.
- Meyer Hemlinson Rosenthal — Agente Evaluador.

Proyecto final de IA Agéntica y Desarrollo Asistido — 2026.
