"""
Zadania, które bot potrafi wykonać: umówić termin, sprawdzić zamówienie,
założyć zwrot.

To są akcje, które Claude może uruchamiać przez funkcje (tool use, czyli
function calling). Wszystkie poniższe funkcje są atrapami: dane trzymane w
pamięci, bez prawdziwej bazy ani kalendarza, dzięki czemu projekt działa bez
niczego poza dwoma API AI. Gdy będziesz gotów wyjść poza demo, podmień ciało
funkcji na wywołanie prawdziwego API albo bazy. TOOL_SCHEMAS (to, co widzi
Claude) nie musi się wtedy w ogóle zmieniać.

UWAGA BEZPIECZEŃSTWA przed podłączeniem prawdziwych systemów:
check_order_status() i process_return_request() działają na dowolnym
order_id, bez sprawdzania, czy pytający jest właścicielem zamówienia. Każdy,
kto rozmawia z botem, może sprawdzić zamówienie albo założyć zwrot, jeśli zna
numer zamówienia lub go zgadnie (a numery w rodzaju "A1001" łatwo zgadnąć po
kolei). Przy danych demo to nieszkodliwe, ale przy prawdziwych zamówieniach to
realny wyciek danych. Zanim podłączysz te funkcje do prawdziwego systemu, dodaj
weryfikację tożsamości, np. poproś też o e-mail albo telefon z zamówienia i
sprawdź, czy się zgadza, tak jak zrobiłby to konsultant ("czy może Pan/Pani
potwierdzić adres e-mail z zamówienia?").
"""

import random
import string
from datetime import datetime, timezone

# --- Dane przykładowe, tylko na potrzeby demo ------------------------------

_FAKE_ORDERS = {
    "A1001": {
        "status": "Wysłane",
        "eta": "24 sierpnia 2026",
        "items": ["Wazon ceramiczny, piaskowy"],
    },
    "A1002": {
        "status": "W realizacji",
        "eta": "27 sierpnia 2026",
        "items": ["Koc waflowy, antracytowy"],
    },
    "A1003": {
        "status": "Dostarczone",
        "eta": "15 sierpnia 2026",
        "items": ["Stolik kawowy z dębu, naturalny"],
    },
}

_booked_appointments = []  # uzupełniane w trakcie działania, znika po restarcie


def _new_reference(prefix: str) -> str:
    return prefix + "".join(random.choices(string.digits, k=6))


# --- Implementacje funkcji -------------------------------------------------
# check_order_status() i process_return_request() celowo nie sprawdzają
# tożsamości: to dane demo, nie ma czego chronić. Przeczytaj UWAGĘ
# BEZPIECZEŃSTWA na górze pliku, zanim podłączysz je do prawdziwego systemu.

def check_order_status(order_id: str) -> dict:
    order = _FAKE_ORDERS.get(order_id.strip().upper())
    if not order:
        return {"found": False, "message": f"Nie znaleziono zamówienia o numerze {order_id}."}
    return {"found": True, "order_id": order_id.strip().upper(), **order}


def book_appointment(customer_name: str, date: str, time: str, service_type: str) -> dict:
    confirmation_id = _new_reference("APT-")
    _booked_appointments.append(
        {
            "id": confirmation_id,
            "customer_name": customer_name,
            "date": date,
            "time": time,
            "service_type": service_type,
            "booked_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    return {
        "confirmed": True,
        "confirmation_id": confirmation_id,
        "message": (
            f"Zarezerwowano: {service_type} dla {customer_name}, {date} o {time}. "
            f"Potwierdzenie: {confirmation_id}."
        ),
    }


def process_return_request(order_id: str, reason: str) -> dict:
    order = _FAKE_ORDERS.get(order_id.strip().upper())
    if not order:
        return {"accepted": False, "message": f"Nie znaleziono zamówienia o numerze {order_id}."}
    rma = _new_reference("RMA-")
    return {
        "accepted": True,
        "rma_number": rma,
        "message": (
            f"Zwrot dla zamówienia {order_id.strip().upper()} został założony. "
            f"Numer RMA: {rma}. Etykietę lub szczegóły odbioru wyślemy mailem "
            "w ciągu 24 godzin."
        ),
    }


# --- Schematy funkcji przekazywane do Claude ------------------------------
# Format opisany tutaj:
# https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview

TOOL_SCHEMAS = [
    {
        "name": "check_order_status",
        "description": (
            "Sprawdź status wysyłki lub realizacji zamówienia klienta po numerze "
            "zamówienia. Użyj, gdy klient pyta, gdzie jest zamówienie albo kiedy "
            "dotrze."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Numer zamówienia, np. 'A1001'.",
                }
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "book_appointment",
        "description": (
            "Umów termin w obsłudze klienta, np. konsultację projektową w domu "
            "klienta albo odbiór osobisty. Przed wywołaniem potwierdź szczegóły "
            "z klientem."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_name": {"type": "string"},
                "date": {
                    "type": "string",
                    "description": "Data w formacie RRRR-MM-DD.",
                },
                "time": {
                    "type": "string",
                    "description": "Godzina, np. '15:00'.",
                },
                "service_type": {
                    "type": "string",
                    "description": "Czego dotyczy termin, np. 'konsultacja projektowa'.",
                },
            },
            "required": ["customer_name", "date", "time", "service_type"],
        },
    },
    {
        "name": "process_return_request",
        "description": (
            "Załóż zwrot zamówienia i nadaj numer zwrotu (RMA). Przed wywołaniem "
            "potwierdź z klientem numer zamówienia i powód."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "reason": {"type": "string"},
            },
            "required": ["order_id", "reason"],
        },
    },
]

TOOL_FUNCTIONS = {
    "check_order_status": check_order_status,
    "book_appointment": book_appointment,
    "process_return_request": process_return_request,
}
