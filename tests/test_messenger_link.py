import unittest
from unittest.mock import patch

from src.services import messenger_service


class CustomerConversationLinkTests(unittest.TestCase):
    def _run(self, conversations):
        def fake_request(method, path, params=None):
            if path.endswith("/conversations"):
                return {"data": conversations}
            return {"id": path, "link": f"https://facebook.com/inbox/{path}"}

        with patch.object(messenger_service, "_get_credentials", return_value=("token", "page1")), \
             patch.object(messenger_service, "_request", side_effect=fake_request):
            return messenger_service.get_customer_conversation_link("psid-2")

    def test_picks_conversation_containing_psid_not_first(self):
        link = self._run([
            {"id": "latest-chat", "participants": {"data": [{"id": "psid-9"}]}},
            {"id": "right-chat", "participants": {"data": [{"id": "page1"}, {"id": "psid-2"}]}},
        ])
        self.assertEqual(link, "https://facebook.com/inbox/right-chat")

    def test_no_matching_participant_returns_none(self):
        link = self._run([
            {"id": "latest-chat", "participants": {"data": [{"id": "psid-9"}]}},
        ])
        self.assertIsNone(link)


if __name__ == "__main__":
    unittest.main()
