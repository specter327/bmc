import os
import unittest
from unittest.mock import patch

from src.discovery import (
    BMCODiscoveryServer,
    DiscoveryError,
    _key,
    _sign,
    _verify,
)


class DiscoveryProtocolTests(unittest.TestCase):
    def test_secret_requires_at_least_32_bytes(self):
        with self.assertRaises(ValueError):
            _key("short")

    def test_hmac_verifies_and_rejects_tampering(self):
        secret = b"x" * 32
        payload = {"protocol": "bmc-discovery", "nonce": "abc"}
        signature = _sign(payload, secret)
        self.assertTrue(_verify({**payload, "signature": signature}, secret))
        self.assertFalse(
            _verify(
                {**payload, "nonce": "changed", "signature": signature},
                secret,
            )
        )

    def test_server_requires_configured_secret(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                BMCODiscoveryServer(secret=None)

    def test_discovery_secret_is_not_embedded_in_server_repr(self):
        server = BMCODiscoveryServer(secret=b"x" * 32)
        self.assertNotIn("x" * 32, repr(server))


if __name__ == "__main__":
    unittest.main()
