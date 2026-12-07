import unittest
from pet_metrics import payload

class TestReport(unittest.TestCase):
    def test_minimal(self):
        item = payload('a'*32, 59, 'b'*32)
        self.assertEqual(item, dict(device='a'*32, version=59, session='b'*32))
    def test_off(self):
        self.assertIsNone(payload('', 59, 'b'*32))

if __name__ == '__main__':
    unittest.main()
