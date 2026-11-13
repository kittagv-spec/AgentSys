export interface ConversationSummary {
  id: string;
  title: string;
  model: string | null;
  created_at: number;
  updated_at: number;
  preview?: string | null;
}

export interface MessageStats {
  elapsed_s?: number;
  output_tokens?: number;
  prompt_tokens?: number;
  tokens_per_s?: number;
  stopped?: boolean;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  model?: string | null;
  stats?: MessageStats;
  created_at: number;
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
