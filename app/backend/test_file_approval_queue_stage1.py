import unittest
from backend.file_approval_queue import ApprovalQueue, payload_hash

class FakeClock:
    def __init__(self): self.now = 100.0
    def __call__(self): return self.now

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.q = ApprovalQueue(ttl_seconds=10, max_pending=2, clock=self.clock)

    def test_exact_payload_claim_once(self):
        args = {"path": "a.txt", "content": "hello"}
        p = self.q.propose("write_text_file", args)
        args["content"] = "tampered"
        self.assertEqual(self.q.inspect(p.approval_id).arguments["content"], "hello")
        claimed = self.q.claim(p.approval_id, p.digest)
        self.assertEqual(claimed.arguments["content"], "hello")
        with self.assertRaises(KeyError): self.q.claim(p.approval_id, p.digest)

    def test_hash_mismatch_rejected(self):
        p = self.q.propose("write_text_file", {"path": "x", "content": "a"})
        with self.assertRaises(ValueError): self.q.claim(p.approval_id, "0" * 64)
        self.assertIsNotNone(self.q.inspect(p.approval_id))

    def test_expiry(self):
        p = self.q.propose("write_text_file", {"path": "x", "content": "a"})
        self.clock.now += 11
        self.assertIsNone(self.q.inspect(p.approval_id))

    def test_capacity(self):
        self.q.propose("a", {})
        self.q.propose("b", {})
        with self.assertRaises(RuntimeError): self.q.propose("c", {})

    def test_reject(self):
        p = self.q.propose("op", {})
        self.assertTrue(self.q.reject(p.approval_id))
        self.assertFalse(self.q.reject(p.approval_id))

if __name__ == "__main__": unittest.main()
