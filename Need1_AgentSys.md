# AgentSys — Need 1: First-Run User Needs

## Purpose
Capture what a first-time user (X) expects AgentSys to provide after downloading and installing it. These are product requirements gathered through the conversation, not yet implementation specifications.

## 1. First launch and model setup
- AgentSys should detect whether Ollama is installed and whether a compatible local model is available.
- If Ollama or a model is missing, AgentSys should offer an in-app setup flow to install/configure Ollama and download a model.
- The user should be able to choose the model storage folder.
- A built-in startup diagnostic script/wizard should inspect CPU, RAM, GPU, OS and available disk space, then recommend suitable model sizes and guide installation.
- Do not depend on a tiny 0.2B model for onboarding; use a deterministic built-in diagnostic/setup workflow instead.
- The chat interface should become usable once a model provider is configured; without one, it should clearly guide the user through setup rather than imply that AI chat is available.

## 2. Chat and everyday assistance
- Provide a straightforward chat interface where the user can ask questions and describe tasks.
- The application should route requests through the configured local model and approved tools.
- The first-run experience should minimise configuration and get the user to a first useful answer quickly.

## 3. Documents and RAG
- Provide a document workspace where the user can select or transfer a library folder.
- Index supported documents in the background and detect changes so only changed/new files need re-indexing.
- Support document retrieval and question answering using RAG.
- Support common formats including PDF, Word, Excel, CSV and text/Markdown.
- Retrieve specific passages or sections on request.
- Answers should include precise source citations, such as page, sheet or section references, and links/open-source actions where possible.
- Provide controls to pause indexing, rescan, inspect status and remove indexed documents.

## 4. Indian market workspace
- Provide an India-focused market module inside AgentSys.
- Include market indices (NIFTY and SENSEX), sector performance, FII/DII activity, watchlists, portfolio tracking, market news, research and price alerts.
- Refresh market information on a configurable schedule during market hours.
- Use reliable market-data sources; do not fabricate or infer prices.
- Connect through an official NSE interface where available or an NSE-authorised market-data vendor.
- Provide an in-app data-source setup flow to configure the provider, credentials (if required), test connectivity and refresh settings.
- Internet access is required for online market data, news and web research; local AI and local document features should continue to work offline.

## 5. Internet and web access
- Provide a clear Settings area to enable/disable internet or web access.
- Allow the user to configure permitted online data sources and test connectivity.
- Keep online access optional; local features should remain available without it.

## 6. Cloud AI configuration
- Allow the user to configure an external cloud AI provider by entering an API key and selecting a model.
- Support a usage preference such as approximately 25% cloud and 75% local, while allowing manual model selection.
- Provide usage/cost limits and visibility into which provider handled each request.
- Require explicit approval before sending data to a cloud provider; make the payload and privacy implications clear.
- Keep local processing as the default for ordinary work.

## 7. Unified model routing
- Provide one AI workspace that can use local or cloud models.
- Automatically choose a provider according to user policy, task needs and availability, while allowing manual override.
- Respect privacy rules, cloud-use budget and usage limits.

## 8. Personal memory and history
- Retain useful preferences, project context, portfolio context and prior decisions across sessions.
- Provide controls to inspect, correct and delete remembered information.
- Keep conversation history accessible and searchable.

## 9. Agent tools and controlled actions
- Provide a tool system for web search, calculations, file analysis, document retrieval, reminders and approved computer actions.
- Show what an agent intends to do before actions that modify files or otherwise carry risk.
- Require explicit approval for writes and elevated-risk actions.
- Keep an audit trail of tool calls, approvals, outcomes and errors.
- Do not allow unrestricted shell or arbitrary command execution.

## 10. Core product principles
- Local-first by default; cloud and internet use are optional and controlled.
- Transparent model/provider selection and clear status when a capability is unavailable.
- User-selected storage locations for downloaded models and document libraries.
- Accurate, source-grounded answers; clearly distinguish live data from delayed data and estimates.
- Clear setup, diagnostics, progress, error handling and recovery.

## Items not yet decided
- Exact model catalogue and hardware-to-model recommendation thresholds.
- Which NSE data source/provider(s) to support first and the licensing/subscription implications.
- Which cloud providers to support initially.
- Exact document formats, file-size limits and indexing policies.
- Which tools ship in the first release versus later releases.
- Whether reminders, calendar, email and other integrations are required.

## 11. Additional capabilities requested

### Coding workspace
- Write, debug, review and test code.

### Task automation
- Schedule recurring jobs and workflows.

### Email and calendar integration
- Read, organise and manage email/calendar information.
- Require approval before sending messages, changing events or performing consequential actions.

### Image and OCR analysis
- Inspect images, scanned documents and diagrams.
- Extract text from images and scanned pages using OCR.

### Personal finance workspace
- Track expenses, investments, bonds, taxes and retirement planning.

### Backup and restore
- Back up and restore settings, memory, conversations and document/vector indexes.
- Include integrity checks and a clear recovery procedure.

### Security centre
- Centralise permissions, API-key protection, audit logs and privacy controls.
- Keep credentials protected and out of prompts, logs and memory.

### Notifications
- Provide desktop alerts for market events, scheduled tasks and pending agent approvals.

### Multi-device access
- Support secure access from another computer or phone.
- Require explicit opt-in, authentication and secure network configuration; do not expose the local backend directly to the public internet.

### Plugin and extension system
- Allow new capabilities to be added without modifying the core application.
- Plugins must declare permissions, inputs/outputs and risk levels, and be independently enabled or disabled.

### Reports and exports
- Generate PDF, Excel, Word and Markdown reports.

### Voice interaction
- Support speech input and spoken responses, with controls to enable or disable voice features.
