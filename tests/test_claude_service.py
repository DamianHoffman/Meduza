"""
Testy pętli funkcji Claude (services/claude_service.py). Klient Claude jest
zastąpiony skryptowaną atrapą, więc każdy test dokładnie steruje tym, o co
"prosi model", i sprawdza, jak pętla na to reaguje.
"""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import bot_config
from services import claude_service

PYTANIE = "Gdzie jest moje zamówienie?"


def text(content):
    return SimpleNamespace(type="text", text=content)


def tool_call(name, arguments, call_id="toolu_1"):
    return SimpleNamespace(type="tool_use", id=call_id, name=name, input=arguments)


def reply(stop_reason, *blocks):
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocks))


class ToolLoopTests(unittest.TestCase):
    def run_loop(self, responses, history=None):
        client = MagicMock()
        if callable(responses):
            client.messages.create.side_effect = responses
        else:
            client.messages.create.side_effect = list(responses)
        with patch.object(claude_service, "_get_client", return_value=client):
            result = claude_service.get_reply(PYTANIE, history or [])
        return result, client

    def test_plain_answer_needs_no_tool(self):
        """zwykła odpowiedź wraca od razu, bez użycia funkcji"""
        result, client = self.run_loop([reply("end_turn", text("Cześć!"))])
        self.assertEqual(result, {"reply": "Cześć!", "tool_used": None})
        self.assertEqual(client.messages.create.call_count, 1)

    def test_tool_result_goes_back_to_claude_as_json(self):
        """funkcja jest wykonywana, a jej wynik wraca do Claude jako poprawny JSON"""
        result, client = self.run_loop([
            reply("tool_use", tool_call("check_order_status", {"order_id": "A1001"})),
            reply("end_turn", text("Już jest w drodze.")),
        ])
        self.assertEqual(result["tool_used"], "check_order_status")
        self.assertEqual(result["reply"], "Już jest w drodze.")
        last_message = client.messages.create.call_args_list[1].kwargs["messages"][-1]
        payload = json.loads(last_message["content"][0]["content"])
        self.assertTrue(payload["found"])
        self.assertEqual(payload["status"], "Wysłane")

    def test_a_failing_tool_call_does_not_crash_the_request(self):
        """wadliwe wywołanie funkcji wraca do Claude jako błąd, zamiast wywracać żądanie"""
        result, client = self.run_loop([
            reply("tool_use", tool_call("book_appointment", {"customer_name": "Sam"})),  # brakuje wymaganych pól
            reply("end_turn", text("Na kiedy i na którą godzinę mam umówić termin?")),
        ])
        self.assertIn("godzin", result["reply"])
        last_message = client.messages.create.call_args_list[1].kwargs["messages"][-1]
        self.assertIn("error", json.loads(last_message["content"][0]["content"]))

    def test_unknown_tool_names_are_reported_back(self):
        """nieznana nazwa funkcji wraca do Claude jako błąd"""
        result, client = self.run_loop([
            reply("tool_use", tool_call("delete_everything", {})),
            reply("end_turn", text("Przepraszam, nie mogę tego zrobić.")),
        ])
        last_message = client.messages.create.call_args_list[1].kwargs["messages"][-1]
        self.assertIn("Unknown tool", json.loads(last_message["content"][0]["content"])["error"])

    def test_iteration_limit_still_returns_a_reply(self):
        """model, który bez końca woła funkcje, trafia na limit, a klient i tak dostaje odpowiedź"""
        result, client = self.run_loop(lambda **_: reply("tool_use", tool_call("check_order_status", {"order_id": "A1001"})))
        self.assertTrue(result["reply"].strip())
        self.assertEqual(client.messages.create.call_count, claude_service.MAX_TOOL_ITERATIONS + 1)

    def test_history_is_kept_and_the_new_message_comes_last(self):
        """wcześniejsze wiadomości są zachowane, a nowa jest ostatnią wiadomością klienta"""
        history = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
        _, client = self.run_loop([reply("end_turn", text("ok"))], history)
        messages = client.messages.create.call_args.kwargs["messages"]
        self.assertEqual(messages[:2], history)
        self.assertEqual(messages[-1], {"role": "user", "content": PYTANIE})


class SystemPromptTests(unittest.TestCase):
    def test_prompt_contains_identity_rules_and_store_documents(self):
        """polecenie systemowe zawiera nazwę bota, reguły i dokumenty sklepu"""
        prompt = claude_service.build_system_prompt()
        self.assertIn(bot_config.BOT_NAME, prompt)
        self.assertIn(bot_config.BUSINESS_NAME, prompt)
        for rule in bot_config.RULES:
            self.assertIn(rule, prompt)
        self.assertIn("Returns Policy", prompt)


if __name__ == "__main__":
    unittest.main()
