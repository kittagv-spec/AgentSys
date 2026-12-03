"""Stage 2 REST bridge for Stage 1's one-shot file approval queue."""
from __future__ import annotations
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from file_approval_queue import ApprovalQueue, payload_hash

router = APIRouter()
queue = ApprovalQueue(ttl_seconds=180, max_pending=32)

class ApprovalDecision(BaseModel):
    reviewed_hash: str

@router.get('/api/file-approvals')
def pending_file_approvals():
    return {'approvals': [
        {'approval_id': p.approval_id, 'operation': p.operation,
         'arguments': p.arguments, 'sha256': p.digest,
         'created_at': p.created_at, 'expires_at': p.expires_at,
         'conversation_id': p.conversation_id}
        for p in queue.list_pending()]}

@router.post('/api/file-approvals/{approval_id}/approve')
def approve_file_operation(approval_id: str, body: ApprovalDecision):
    try:
        item = queue.claim(approval_id, body.reviewed_hash)
    except KeyError as e:
        raise HTTPException(404, 'Approval missing or expired') from e
    except (ValueError, RuntimeError) as e:
        raise HTTPException(409, str(e)) from e
    # Execution happens only after one-time claim of the exact reviewed payload.
    from tools import execute
    result, ok = execute(item.operation, item.arguments)
    if item.conversation_id:
        try:
            import main as _main
            _main.store.add_message(
                item.conversation_id, "assistant",
                f"{'Completed' if ok else 'Failed'} `{item.operation}`:\n{result}",
                stats={"steps": [{"name": item.operation, "args": item.arguments,
                                  "ok": bool(ok), "summary": str(result)[:500]}]})
        except Exception:  # noqa: BLE001 - the file op already ran; chat note is best-effort
            pass
    return {'approval_id': approval_id, 'operation': item.operation,
            'sha256': item.digest, 'ok': bool(ok), 'result': str(result)}

@router.post('/api/file-approvals/{approval_id}/reject')
def reject_file_operation(approval_id: str):
    if not queue.reject(approval_id):
        raise HTTPException(404, 'Approval missing or expired')
    return {'approval_id': approval_id, 'rejected': True}


def propose(operation: str, arguments: dict[str, Any],
            conversation_id: str | None = None):
    return queue.propose(operation, arguments, conversation_id=conversation_id)
