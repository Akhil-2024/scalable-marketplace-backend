import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.orders import quantities
from app.security import hash_password,verify_password,issue,subject
import jwt


class CoreTests(unittest.TestCase):
    def test_aggregate_and_sort(self):
        items=[SimpleNamespace(productId=i,quantity=q) for i,q in [(4,1),(2,3),(4,2)]]
        self.assertEqual(quantities(items),[(2,3),(4,3)])
    def test_password(self):
        hashed=hash_password("BuyerPass123!")
        self.assertTrue(verify_password("BuyerPass123!",hashed))
        self.assertFalse(verify_password("wrong",hashed))
        with self.assertRaises(ValueError):
            hash_password("short")
    def test_jwt(self):
        with patch.dict(os.environ,{"JWT_SECRET":"a"*32}):
            token=issue(42)
            self.assertEqual(subject(token),42)
        with patch.dict(os.environ,{"JWT_SECRET":"b"*32}):
            with self.assertRaises(jwt.InvalidTokenError):
                subject(token)
