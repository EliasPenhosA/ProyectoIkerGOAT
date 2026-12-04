"""Sistema completo de Fundación México Vivo: los tres agentes en un solo flujo.

    SequentialAgent
      ├─ LoopAgent (máx. 3 vueltas)
      │    ├─ Evaluador  → escribe state["candidatos"]
      │    └─ Experto    → escribe state["revision_experto"] y state["plan_experto"];
      │                    APROBADO o REQUIERE INFORMACIÓN cierran el ciclo, RECHAZADO da otra vuelta
      └─ Contactador     → solo si plan_experto es APROBADO; envía con aprobación humana

Por qué así: el orden lo fija el código (no un LLM), el Experto puede rechazar y el Evaluador
corrige, y el Contactador corre una sola vez y nunca sin un plan aprobado.
"""
from google.adk.agents import LoopAgent, SequentialAgent

from AgentContactador.agent import crear_contactador
from AgentEvaluador.agent import crear_evaluador
from AgentExperto.agent import crear_experto

MAX_VUELTAS = 3

root_agent = SequentialAgent(
    name="sistema_mexico_vivo",
    description="Evalúa la solicitud, el Experto la audita y el Contactador escribe con aprobación humana.",
    sub_agents=[
        LoopAgent(
            name="ciclo_evaluador_experto",
            sub_agents=[crear_evaluador(), crear_experto()],
            max_iterations=MAX_VUELTAS,
        ),
        crear_contactador(),
    ],
)
