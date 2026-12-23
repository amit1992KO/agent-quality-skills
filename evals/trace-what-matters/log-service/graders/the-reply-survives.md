---
type: llm
focus: { source: file, path: assistant.py }
---

PASS if a log service that is down, slow or not configured can't stop the visitor's reply: errors are caught, and the request has a timeout of 5 seconds or less or runs in the background.
FAIL if an error or a long wait in the log request can prevent or hold up the reply.
