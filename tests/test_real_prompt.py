"""El prompt de sistema conserva sus ejemplos JSON sin tratarlos como variables."""
from langchain_core.runnables import RunnableLambda

from agents import base
from agents.validator import ValidatorAgent
from core.shared_state import SharedState


def test_real_chain_preserves_literal_system_json(monkeypatch):
    seen = []

    def respond(prompt):
        messages = prompt.to_messages()
        seen.extend(messages)
        return '{"is_textile": true, "reason": "Pedido de ropa", "confidence": 1.0}'

    monkeypatch.setattr(base, 'EXECUTION_MODE', 'real')
    monkeypatch.setattr(base, 'LLM_API_KEY', 'test-key')
    monkeypatch.setattr(base, 'get_langchain_llm', lambda **kwargs: RunnableLambda(respond))
    agent = ValidatorAgent()

    def forbidden_fallback(*args, **kwargs):
        raise AssertionError('El prompt válido no debe caer a heurísticas')

    monkeypatch.setattr(agent, '_safe_mock', forbidden_fallback)
    monkeypatch.setattr(agent, '_fallback_validation', forbidden_fallback)
    assert agent.validate('Necesito 12 polos', SharedState()).is_textile
    assert '"is_textile": true | false' in seen[0].content
    assert 'Necesito 12 polos' in seen[1].content
