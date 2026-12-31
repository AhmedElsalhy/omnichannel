import unittest
from unittest.mock import patch

from src.services import messenger_service


class CustomerConversationLinkTests(unittest.TestCase):
    def _run(self, conversations):
        def fake_request(method, path, params=None):
            if path.endswith("/conversations"):
                return {"data": conversations}
            return {"id": path, "link": f"https://business.facebook.com/latest/inbox/all/?selected_item_id={path}"}

        with patch.object(messenger_service, "_get_credentials", return_value=("token", "page1")), \
             patch.object(messenger_service, "_request", side_effect=fake_request):
            return messenger_service.get_customer_conversation_link("psid-2")

    def test_picks_conversation_containing_psid_not_first(self):
        link = self._run([
            {"id": "latest-chat", "participants": {"data": [{"id": "psid-9"}]}},
            {"id": "t_1002", "link": "https://business.facebook.com/latest/inbox/all/?selected_item_id=1002", "participants": {"data": [{"id": "page1"}, {"id": "psid-2"}]}},
        ])
        self.assertEqual(link, "https://business.facebook.com/latest/inbox/all/?selected_item_id=1002")

    def test_no_matching_participant_returns_none(self):
        link = self._run([
            {"id": "latest-chat", "participants": {"data": [{"id": "psid-9"}]}},
        ])
        self.assertIsNone(link)


if __name__ == "__main__":
    unittest.main()


class CustomerConversationInfoTests(unittest.TestCase):
    def test_participant_name_is_returned(self):
        def fake_request(method, path, params=None):
            if path.endswith("/conversations"):
                return {"data": [
                    {"id": "t_1001", "link": "https://business.facebook.com/latest/inbox/all/?selected_item_id=1001", "participants": {"data": [
                        {"id": "page1", "name": "My Page"},
                        {"id": "psid-2", "name": "Omar Khaled"},
                    ]}},
                ]}
            return {"id": path, "link": "https://business.facebook.com/latest/inbox/all/?selected_item_id=1001"}

        with patch.object(messenger_service, "_get_credentials", return_value=("token", "page1")), \
             patch.object(messenger_service, "_request", side_effect=fake_request):
            info = messenger_service.get_customer_conversation_info("psid-2")
        self.assertEqual(info["name"], "Omar Khaled")
        self.assertEqual(info["link"], "https://business.facebook.com/latest/inbox/all/?selected_item_id=1001")
