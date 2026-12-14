# Agent models and reasoning effort

- Use 6.2 Sol at Ultra as the default lead for orchestration. Sol can investigate, implement, and verify consequential changes. Use at least High effort for consequential work. When a Sol subagent implements a consequential change, the lead reviews the diff and verification before accepting it.
- Limit 6.2 Luna to routine, reversible work. Keep Luna out of consequential tasks, including investigation and patch preparation.
- Do not spawn Astra agents until the user explicitly revisits and approves their use.
- Use Medium effort by default for routine work. Low is suitable for mechanical tasks.

Treat changes to inter-node networking, service exposure, credentials or access, persistent data, resource pool membership, and agent permissions as consequential. The project approval requirements apply at every effort level. See [AGENTS.md](../AGENTS.md).
