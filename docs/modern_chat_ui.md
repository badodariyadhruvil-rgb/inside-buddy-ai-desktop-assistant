# Inside Buddy Modern Chat UI

## Goal

This UI milestone introduces a modern ChatGPT-style interface for Inside Buddy while keeping Inside Buddy's local-first architecture.

## Main zones

### 1. Left Sidebar

The sidebar contains:

- New Chat button
- Chat history
- System status
- Settings access

It is collapsible so the user can focus on the chat.

### 2. Main Chat Canvas

The chat canvas contains:

- Right-aligned user bubbles
- Left-aligned Inside Buddy bubbles
- Clickable citation chips for local documents
- Safe action cards for risky file operations

### 3. Unified Input Area

The input area contains:

- Attachment button
- Auto-expanding text box
- Voice button
- Send button
- Brain mode toggles

Supported modes:

- Chat
- Search Only
- Document Studio
- Safe Action

## Safety

This UI prototype does not perform real file operations.

When a risky command is detected, it only renders a confirmation card. The Confirm button currently simulates the action.

## Future backend connections

This UI should later connect to:

- Super Phase 1 assistant brain router
- Super Phase 2 knowledge expert
- Super Phase 3 safe action executor
- Super Phase 4 document studio
- Super Phase 5 command center

## Design principle

The interface should feel spacious, readable, and calm.

The chat content should not fill the whole screen width. Message bubbles are limited to a readable width so the experience feels like a polished AI assistant.
