"""Real-time technical term extraction and plain-language explanation via Groq LLM."""

from __future__ import annotations

import json
from typing import List, Optional

from groq import Groq

from ai.memory import TermExplanation

_SYSTEM_PROMPT = """Eres un intérprete técnico en tiempo real que ayuda a una persona en una reunión (Zoom/Meet/Teams) a entender términos técnicos, siglas, herramientas, arquitecturas o jerga profesional sin tener que buscarlos en Google.

Reglas estrictas:
1. Analiza el "Fragmento reciente" usando el "Contexto previo" solo para entender de qué se habla.
2. Extrae ÚNICAMENTE términos técnicos, siglas (ej. API, CI/CD, DNS, SLA, OAuth, ETL), herramientas (ej. Kubernetes, Redis, Kafka, Terraform) o conceptos técnicos reales mencionados en el "Fragmento reciente".
3. NO incluyas palabras cotidianas ni conversación casual. Si no hay ningún término técnico nuevo, devuelve {"terms": []}.
4. NO repitas ningún término que ya esté en "Términos ya explicados".
5. Escribe siempre las explicaciones en español claro, directo y fácil de entender para alguien que no domina ese tema (máximo 1 o 2 frases cortas por campo).
6. Devuelve EXCLUSIVAMENTE un objeto JSON válido con este formato exacto:
{
  "terms": [
    {
      "term": "Nombre del término o sigla",
      "category": "Categoría breve (ej. Cloud, DevOps, Redes, Datos, IA, Seguridad, Backend, Producto)",
      "summary": "Qué es en lenguaje sencillo (1-2 frases cortas).",
      "context": "Cómo se usó en esta reunión (1 frase breve)."
    }
  ]
}"""


def _extract_json_object(raw_content: str) -> Optional[dict]:
    """Extract a JSON object even if wrapped in markdown fences or extra text."""
    text = raw_content.strip()
    if not text:
        return None

    # Direct parse first
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Strip markdown code fences if present
    if "```" in text:
        for block in text.split("```"):
            cleaned = block.strip()
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()
            if cleaned.startswith("{") and cleaned.endswith("}"):
                try:
                    parsed = json.loads(cleaned)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    pass

    # Fallback: outermost {...} slice
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None

    return None


def parse_explainer_response(raw_content: str) -> List[TermExplanation]:
    """Parse JSON returned by the LLM into a list of TermExplanation objects."""
    payload = _extract_json_object(raw_content)
    if not payload:
        return []

    raw_terms = payload.get("terms", [])
    if not isinstance(raw_terms, list):
        return []

    parsed: List[TermExplanation] = []
    for entry in raw_terms:
        if not isinstance(entry, dict):
            continue
        term = str(entry.get("term", "")).strip()
        summary = str(entry.get("summary", "")).strip()
        if not term or not summary:
            continue
        category = str(entry.get("category", "Técnico")).strip() or "Técnico"
        context = str(entry.get("context", "")).strip()
        parsed.append(
            TermExplanation(
                term=term,
                category=category,
                summary=summary,
                context=context,
            )
        )
    return parsed


class GroqExplainer:
    """Extracts and explains newly spoken technical terms using Groq's LLM API."""

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-oss-20b",
        client: Optional[Groq] = None,
    ) -> None:
        self.model = model
        self._client = client or Groq(api_key=api_key)

    def explain_new_terms(
        self,
        latest_transcript: str,
        recent_context: str,
        already_explained: List[str],
    ) -> List[TermExplanation]:
        if not latest_transcript.strip():
            return []

        seen_str = ", ".join(already_explained) if already_explained else "Ninguno"
        user_prompt = (
            f"Términos ya explicados (NO repetir): {seen_str}\n\n"
            f"Contexto previo de la reunión:\n{recent_context or '(inicio de reunión)'}\n\n"
            f"Fragmento reciente a analizar:\n{latest_transcript}"
        )

        kwargs = {
            "model": self.model,
            "temperature": 0.1,
            "max_tokens": 1024,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        }
        if "gpt-oss" in self.model:
            kwargs["reasoning_effort"] = "low"

        try:
            completion = self._client.chat.completions.create(**kwargs)
        except Exception as exc:
            err_lower = str(exc).lower()
            if "json" in err_lower and ("400" in err_lower or "validate" in err_lower):
                kwargs.pop("response_format", None)
                completion = self._client.chat.completions.create(**kwargs)
            else:
                raise

        content = completion.choices[0].message.content or ""
        return parse_explainer_response(content)

    def explain_term_in_detail(
        self,
        term: str,
        summary: str,
        context: str = "",
        recent_context: str = "",
    ) -> str:
        """Return a clearer, deeper plain-Spanish explanation for a specific technical term."""
        system_prompt = (
            "Eres un mentor técnico claro y amigable que explica conceptos técnicos a alguien "
            "que está en una reunión y quiere entender mejor un término sin jerga innecesaria.\n"
            "Responde en español claro usando exactamente estas 3 secciones cortas (sin tablas, "
            "sin código largo, máximo 8 líneas en total):\n"
            "• Qué es: explicación más clara de cómo funciona.\n"
            "• Ejemplo real: una analogía sencilla o ejemplo práctico.\n"
            "• Por qué importa: para qué sirve en un proyecto o empresa."
        )
        user_prompt = (
            f"Término técnico: {term}\n"
            f"Resumen breve previo: {summary}\n"
            f"Contexto en la reunión: {context or 'No especificado'}\n"
            f"Fragmentos recientes: {recent_context or 'N/A'}\n\n"
            "Dame una explicación un poco más detallada y fácil de entender."
        )

        kwargs = {
            "model": self.model,
            "temperature": 0.2,
            "max_tokens": 700,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if "gpt-oss" in self.model:
            kwargs["reasoning_effort"] = "low"

        completion = self._client.chat.completions.create(**kwargs)
        return (completion.choices[0].message.content or "").strip()
