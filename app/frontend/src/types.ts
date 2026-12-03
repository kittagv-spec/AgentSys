export interface ConversationSummary {
  id: string;
  title: string;
  model: string | null;
  created_at: number;
  updated_at: number;
  created_at_utc?: string;
  updated_at_utc?: string;
  preview?: string | null;
}

export interface ToolStep {
  name: string;
  args?: Record<string, unknown>;
  ok?: boolean;
  duration_ms?: number;
  summary?: string;
}

export interface MessageStats {
  first_token_s?: number;
  elapsed_s?: number;
  output_tokens?: number;
  prompt_tokens?: number;
  tokens_per_s?: number;
  stopped?: boolean;
  cloud?: boolean;
  adapter?: string;
  steps?: ToolStep[];
}

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  model?: string | null;
  stats?: MessageStats;
  steps?: ToolStep[];
  created_at: number;
  created_at_utc?: string;
}

export interface MemoryCandidate {
  id: string;
  candidate: string;
  sensitive: number;
  status: "candidate" | "approved" | "discarded";
  created_at: number;
  source_message_id: string;
}

export interface MemoryContext {
  summary: string;
  updated_at: number | null;
  candidates: MemoryCandidate[];
}

export interface ModelInfo {
  name: string;
  cloud: boolean;
  size_bytes: number | null;
  digest: string | null;
  modified: string | null;
}

export interface Health {
  version?: string;
  ok: boolean;
  ollama: boolean;
  ollama_version: string | null;
  base_url: string;
}

// -- Phase 3: bounded agent runtime --------------------------------------------

export type RunStateName =
  | "received"
  | "planning"
  | "awaiting_policy"
  | "awaiting_approval"
  | "executing"
  | "observing"
  | "replanning"
  | "answering"
  | "validating"
  | "complete"
  | "failed"
  | "cancelled"
  | "denied"
  | "budget_exhausted";

export interface RuntimeTool {
  name: string;
  version: string;
  description: string;
  risk: "safe" | "elevated" | "controlled_write";
  side_effect: "none" | "read" | "write";
  requires_approval: boolean;
  owner: string;
}

export interface RuntimeRecipe {
  name: string;
  description: string;
  slots: Record<string, string>;
}

export interface RunStep {
  id: string;
  run_id: string;
  step_index: number;
  tool: string;
  tool_version: string;
  args: Record<string, unknown>;
  result: string | null;
  ok: boolean;
  decision: string;
  error_class: string | null;
  approval_id: string | null;
  attempt: number;
  duration_ms: number | null;
  started_at: number;
  finished_at: number | null;
  finished: boolean;
}

export interface RuntimeApproval {
  id: string;
  run_id: string;
  step_index: number;
  tool: string;
  tool_version: string;
  args: Record<string, unknown>;
  payload_hash: string;
  created_at: number;
  expires_at: number;
  used_at: number | null;
}

export interface RunRecord {
  id: string;
  conversation_id: string | null;
  model: string | null;
  goal: string;
  recipe: string | null;
  state: RunStateName;
  plan: { steps: Array<{ tool: string; args: Record<string, unknown>; note: string }>; recipe: string | null; summary: string } | null;
  reason: string | null;
  started_at: number;
  updated_at: number;
  deadline_at: number | null;
  finished_at: number | null;
}

export interface AuditEvent {
  id: string;
  correlation_id: string;
  run_id: string | null;
  step_id: string | null;
  type: string;
  ts: number;
  ts_utc: string;
  redaction_level: string;
  payload: Record<string, unknown> | null;
}

export interface RunDetail {
  run: RunRecord;
  steps: RunStep[];
  approvals: RuntimeApproval[];
  audit: AuditEvent[];
}
