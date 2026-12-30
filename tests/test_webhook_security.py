import hashlib
import hmac
import unittest

from src.helpers.webhook_security import verify_meta_signature, verify_waha_signature


class MetaSignatureTests(unittest.TestCase):
    def test_valid_signature(self):
        body = b'{"object":"page"}'
        signature = hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
        self.assertTrue(verify_meta_signature(body, f"sha256={signature}", "app-secret"))

    def test_tampered_body_rejected(self):
        signature = hmac.new(b"app-secret", b"original", hashlib.sha256).hexdigest()
        self.assertFalse(verify_meta_signature(b"tampered", f"sha256={signature}", "app-secret"))

    def test_missing_header_rejected(self):
        self.assertFalse(verify_meta_signature(b"body", None, "app-secret"))


class WahaSignatureTests(unittest.TestCase):
    def test_valid_hmac(self):
        body = b'{"event":"message"}'
        signature = hmac.new(b"hook-secret", body, hashlib.sha512).hexdigest()
        self.assertTrue(verify_waha_signature(body, signature, None, "hook-secret"))

    def test_shared_secret_header(self):
        self.assertTrue(verify_waha_signature(b"body", None, "hook-secret", "hook-secret"))
        self.assertFalse(verify_waha_signature(b"body", None, "wrong", "hook-secret"))

    def test_missing_headers_rejected(self):
        self.assertFalse(verify_waha_signature(b"body", None, None, "hook-secret"))


if __name__ == "__main__":
    unittest.main()
