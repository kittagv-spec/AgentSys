import sys, pathlib, importlib.util, types

# tests expect AgentSys backend modules on PYTHONPATH when installed
from file_approval_queue import ApprovalQueue, payload_hash

def test_queue_snapshot_and_single_claim():
    q = ApprovalQueue()
    args = {'path': 'D:/AgentSys/demo.txt', 'content': 'safe'}
    p = q.propose('write_text_file', args)
    args['content'] = 'mutated'
    item = q.claim(p.approval_id, p.digest)
    assert item.arguments['content'] == 'safe'
    try:
        q.claim(p.approval_id, p.digest)
        assert False, 'second claim should fail'
    except KeyError:
        pass

def test_digest_detects_review_mismatch():
    q = ApprovalQueue()
    p = q.propose('write_text_file', {'path':'x','content':'a'})
    try:
        q.claim(p.approval_id, '0'*64)
        assert False, 'mismatched review digest should fail'
    except ValueError:
        pass

def test_propose_rejects_non_json_values():
    q = ApprovalQueue()
    try:
        q.propose('write_text_file', {'bad': object()})
        assert False, 'non-JSON value should fail'
    except (TypeError, ValueError):
        pass
