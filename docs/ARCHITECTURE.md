# Architecture and design decisions

## Why Streamlit + Groq + Docker

The selected release prioritizes a fully runnable Python-first experience on a Windows laptop. Streamlit reduces frontend setup, Groq provides hosted inference without local GPU requirements, and Docker makes the runtime reproducible.

## MCP is the integration contract

The agent does not call Python tool functions directly. It asks the MCP client manager to discover MCP tool schemas and invoke a qualified tool name. The client launches the corresponding server over STDIO, initializes an MCP session, lists tools or calls a tool, and returns content to the agent. This is the key demonstration of Model Context Protocol.

## Why separate MCP servers

Web research, knowledge persistence and analytics have distinct responsibilities. Keeping them in separate processes makes ownership, permissions, testing and eventual independent deployment clearer.

## Why local SQLite in release 0.1

A single-user portfolio MVP should run with one Docker command and no separate database setup. SQLite persists data in a Docker volume. PostgreSQL/pgvector and Redis are planned for concurrent multi-user deployment.

## Execution boundaries

- The model proposes tool calls; it does not execute tools itself.
- The MCP client routes only to registered server IDs and discovered tools.
- Each server validates its own inputs.
- Web content is untrusted input.
- The release intentionally excludes arbitrary shell execution and destructive external actions.
