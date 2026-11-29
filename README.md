# 🧵 Fábrica de Ropa — Sistema Multiagente

[![CI](https://github.com/Jhordy-Salirrosas/Multiagente-Automatizacion/actions/workflows/ci.yml/badge.svg?branch=mejora%2Frepo-v2-gemini)](https://github.com/Jhordy-Salirrosas/Multiagente-Automatizacion/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-1C3C3C)](https://python.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-flujos-1C3C3C)](https://langchain-ai.github.io/langgraph/)
[![Streamlit](https://img.shields.io/badge/Streamlit-interfaz-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![MIT](https://img.shields.io/badge/Licencia-MIT-blue.svg)](LICENSE)

Sistema Python para automatizar dos procesos de una fábrica de ropa: la atención de pedidos personalizados y la compra de materiales. Un orquestador coordina diez agentes especializados mediante estado compartido y mensajes estructurados: **11 agentes en los dos procesos principales**. Ofrece interfaz Streamlit, CLI, cotizaciones, persistencia SQLite, aprobación humana de presupuestos y notificaciones locales; puede utilizar Gemini mediante LangChain o funcionar sin credenciales con heurísticas en modo mock.

## Demo

Captura real de la aplicación Streamlit ejecutándose en modo mock, sin credenciales ni llamadas al LLM:

![Aplicación Streamlit en modo mock](docs/demo-streamlit.png)

Para ejecutar la demostración por terminal:

```bash
EXECUTION_MODE=mock LLM_API_KEY= python main.py --demo
```

Los correos se guardan como archivos HTML locales; no se envían por SMTP. Las compras y pagos de demostración son simulados.

## Arquitectura

```mermaid
flowchart TB
    UI[Streamlit / CLI] --> O[Orchestrator]
    subgraph P1[Proceso 1: Realizar pedido]
        V[ValidatorAgent] --> D[DataCollectorAgent]
        D --> PR[PricingAgent]
        PR --> RE[RegistryAgent]
        RE --> N[NotifierAgent]
    end
    subgraph P2[Proceso 2: Compra de materiales]
        MP[MaterialPlannerAgent] --> B[BudgetAgent]
        B --> A[ApprovalAgent / aprobación humana]
        A --> S[SupplierAgent]
        S --> PN[ProductionAgent]
    end
    O --> V
    O --> MP
    O <--> ST[SharedState + mensajes MCP internos]
    ST <--> EB[EventBus + métricas]
    RE --> DB[(SQLite)]
    N --> EM[Correos HTML locales]
    PN --> NF[Notificaciones de producción locales]
    B -. recuperación opcional .-> RAG[RAG: recuperación densa + BM25]
    O -. consultas por identificador .-> T[TrackingAgent auxiliar]
```

El recuento de 11 corresponde al orquestador y a los diez especialistas de los flujos principales. `TrackingAgent` es un auxiliar adicional que se instancia bajo demanda para consultar pedidos existentes; no forma parte de esas dos cadenas de procesamiento. `BaseAgent` aporta ejecución LCEL, respuestas mock y reintentos. Los módulos `langgraph_flow/` y `deep_agent/` ofrecen variantes de coordinación y planificación, no procesos de negocio adicionales.

### Estados del flujo

```mermaid
stateDiagram-v2
    [*] --> initial
    initial --> validating
    validating --> rejected: pedido no válido
    validating --> collecting_data: pedido válido
    collecting_data --> quoting: datos completos
    quoting --> waiting_confirmation
    waiting_confirmation --> registering: confirmación
    registering --> notifying
    notifying --> complete
    rejected --> [*]
    complete --> [*]

    [*] --> planning_materials: iniciar compra
    planning_materials --> estimating_budget
    estimating_budget --> waiting_budget_approval
    waiting_budget_approval --> purchasing: aprobar
    waiting_budget_approval --> purchase_complete: rechazar / cancelar
    purchasing --> notifying_production
    notifying_production --> purchase_complete
    purchase_complete --> [*]
```

El diagrama refleja las transiciones del orquestador actual. `waiting_reception` está definido en el catálogo de estados, pero ese camino no se utiliza en la secuencia síncrona actual de compra.

### Comunicación MCP

`core/mcp_messages.py` define mensajes Pydantic con emisor, receptor, intención, contenido, marcas temporales y resultados tipados. `SharedState` conserva su historial, centraliza los resultados y serializa actualizaciones con un bloqueo; `EventBus` permite suscripciones locales a eventos de validación, registro y compra. **MCP es la mensajería interna del proyecto: no se expone un servidor externo de Model Context Protocol.** Las métricas registran invocaciones, latencias y resultados en `data/metrics.jsonl`.

### Estructura

```text
.
├── app.py                 # Interfaz Streamlit
├── main.py                # CLI, demo y métricas
├── config.py              # Configuración y cliente LLM
├── agents/                # Orquestador, especialistas y seguimiento auxiliar
├── core/                  # Estado, contratos, mensajes, eventos y métricas
├── tools/                 # Cotizaciones, SQLite, PDF, correos y compras
├── langgraph_flow/        # Grafos de pedidos y materiales, aprobación HITL
├── deep_agent/            # Planificación y subagentes
├── rag/                   # Documentos, ingesta y recuperación híbrida
├── evaluation/            # Conjunto de evaluación e integración LangSmith
├── prompts/               # Catálogo de instrucciones
├── data/                  # Cuatro catálogos JSON semilla
├── tests/                 # Pruebas de dominio, configuración e interfaz
├── docs/                  # Documentos del proyecto, memorias y captura real
├── .github/workflows/ci.yml
├── .env.example
├── requirements.txt
├── pyrightconfig.json
└── LICENSE
```

## Instalación rápida

Requiere **Python 3.11 o posterior**. Ejecutar desde la raíz del repositorio:

```bash
git clone https://github.com/Jhordy-Salirrosas/Multiagente-Automatizacion.git
cd Multiagente-Automatizacion
python -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Antes de iniciar, completar la clave en `.env` o seleccionar `EXECUTION_MODE=mock`. El archivo `.env` no se versiona. La instalación completa incluye dependencias de RAG y puede descargar paquetes de tamaño considerable; la primera utilización de embeddings en modo real requiere descargar su modelo.

## Configuración del LLM

### Google Gemini — opción predeterminada

1. Abrir [Google AI Studio](https://aistudio.google.com/apikey) y generar una API key. Dispone de nivel gratuito sin tarjeta, sujeto a disponibilidad y cuotas de Google.
2. Sustituir el marcador de `LLM_API_KEY` en `.env` por la clave personal.
3. Mantener los siguientes valores y reiniciar la aplicación:

```dotenv
EXECUTION_MODE=real
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.0-flash
LLM_API_BASE=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_API_KEY=PEGA_TU_CLAVE_AQUI
```

El cliente es `langchain_openai.ChatOpenAI`: utiliza el endpoint compatible con OpenAI de Gemini. El modelo puede ajustarse con `LLM_MODEL` según la disponibilidad de la cuenta. No publicar claves ni archivos `.env`.

### Alternativas

Reemplazar conjuntamente proveedor, modelo, endpoint y clave; los ejemplos completos están en [.env.example](.env.example).

| Proveedor | `LLM_PROVIDER` | `LLM_MODEL` | `LLM_API_BASE` |
| --- | --- | --- | --- |
| OpenAI directo | `openai` | `gpt-4o-mini` | `https://api.openai.com/v1` |
| DeepSeek | `deepseek` | `deepseek-chat` | `https://api.deepseek.com` |

### Modo mock y observabilidad

`EXECUTION_MODE=mock` desactiva el LLM incluso si hay una clave. Sin clave, la interfaz también muestra una advertencia visible de modo MOCK; la CLI conserva su validación de configuración para el modo real. Las respuestas mock son heurísticas, no inferencias del modelo. El presupuesto mock no descarga embeddings ni consulta RAG.

LangSmith es opcional: configurar `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` y `LANGSMITH_TRACING=true` únicamente si se desea activar su trazabilidad. Por defecto permanece desactivado.

## Verificación

```bash
pytest tests/ -v
EXECUTION_MODE=mock LLM_API_KEY= python main.py --demo
```

La suite contiene **53 pruebas** y se ejecuta sin credenciales de proveedores. Cubre validación de pedidos, precios, contratos MCP, estado compartido, presupuestos, aprobación humana, flujo de materiales, configuración de clientes compatibles y aviso mock en Streamlit. GitHub Actions ejecuta la misma suite en Python 3.11 en cada push y pull request.

Solo se versionan los catálogos semilla `price_table.json`, `valid_garments.json`, `materials_catalog.json` y `suppliers.json`. Las bases SQLite, comprobantes, correos, notificaciones, métricas e índices RAG generados quedan fuera de Git y se crean durante la ejecución.

## Características

- Validación de prendas, cantidades, tallas y personalización del pedido.
- Cotizaciones con tabla de precios, registro SQLite y comprobantes PDF.
- Planificación de materiales con existencias y compras complementarias.
- Estimación de presupuesto y aprobación o rechazo humano antes de comprar.
- Selección de proveedor y notificación local al área de producción.
- Estado compartido, mensajería tipada, eventos y métricas por componente.
- Ejecución con Gemini, OpenAI, DeepSeek o heurísticas sin credenciales.
- Variantes LangGraph, aprobación HITL, RAG híbrido y evaluación opcional.

## Equipo

- Caipo Trujillo, Sonia
- Sánchez Vargas, Daniela
- Díaz Uceda, Carlos
- Salirrosas Vasquez, Jhordy

Curso: Automatización Inteligente de Procesos · Grupo 01 · UPAO, 2026.

Docente: Luis Vladimir Urrelo Huamán.

Licencia [MIT](LICENSE).
