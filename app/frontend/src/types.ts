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

export interface ModelInfo {
  name: string;
  cloud: boolean;
  size_bytes: number | null;
  digest: string | null;
  modified: string | null;
}

export interface Health {
  ok: boolean;
  ollama: boolean;
  ollama_version: string | null;
  base_url: string;
}
