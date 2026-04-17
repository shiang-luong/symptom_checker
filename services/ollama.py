import requests

DEFAULT_HOST = "localhost"
DEFAULT_MODEL = "gpt-oss:20b"

SYSTEM_PROMPT = (
    "You are a medical triage assistant. Based on the symptoms described, "
    "give a clear and concise recommendation on whether the person should:\n"
    "1. Go to an emergency room immediately\n"
    "2. Schedule a doctor appointment soon\n"
    "3. Monitor symptoms at home with self-care\n\n"
    "Be direct and practical. Keep your response under 120 words. "
    "End with one of these exact verdicts on its own line: "
    "VERDICT: VISIT A DOCTOR or VERDICT: MANAGE AT HOME\n\n"
    "Important: You are not diagnosing. You are only assessing urgency."
)


def analyze_symptoms(
    symptoms: str,
    host: str = DEFAULT_HOST,
    model: str = DEFAULT_MODEL,
) -> tuple[str, bool]:
    """
    Returns (response_text, needs_doctor).
    Raises an Exception with a user-friendly message on failure.
    """
    url = f"http://{host}:11434/api/generate"
    payload = {
        "model": model,
        "prompt": f"{SYSTEM_PROMPT}\n\nPatient symptoms: {symptoms}",
        "stream": False,
    }

    try:
        response = requests.post(url, json=payload, timeout=120)
        response.raise_for_status()
        text = response.json()["response"].strip()
        needs_doctor = "VERDICT: VISIT A DOCTOR" in text.upper()
        return text, needs_doctor
    except requests.exceptions.ConnectionError:
        raise Exception(
            f"Cannot connect to Ollama at {host}.\n\n"
            "Make sure Ollama is running:\n"
            "  1. Open a terminal\n"
            "  2. Run: ollama serve\n\n"
            "If using a phone, set the correct PC IP in Settings."
        )
    except requests.exceptions.Timeout:
        raise Exception(
            "Request timed out. The model may still be loading — please try again."
        )
    except Exception as exc:
        raise Exception(f"Unexpected error: {exc}")
