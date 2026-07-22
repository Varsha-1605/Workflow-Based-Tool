# 1. Subscription Cancellation Workflow

```text
                    Start (Webhook)
                           │
                           ▼
                       JSON
                           │
                           ▼
                    Set Variable
                           │
                           ▼
                  Database Query
                           │
                           ▼
                   Chat Model
                           │
                           ▼
                  Prompt Template
                           │
                           ▼
                      AI Agent
                           │
                           ▼
                   Output Parser
                           │
                           ▼
                           If
                (Eligible for Retention?)
                    ┌────────┴────────┐
                  YES                NO
                   │                  │
                   ▼                  ▼
             HTTP Request      HTTP Request
          (Retention Offer)   (Cancel Subscription)
                   │                  │
                   ▼                  ▼
                 Wait          Database Update
                   │                  │
                   ▼                  ▼
                  If           HTTP Request
        (Accepted Offer?)      (Notify CRM)
             ┌────┴────┐             │
           YES        NO             │
            │          │             │
            ▼          ▼             ▼
     Database Update  HTTP Request  Webhook Response
     (Keep Active)   (Cancel API)         │
            │          │                  ▼
            ▼          ▼                 End
      HTTP Request  Database Update
      (Update CRM)        │
            │             ▼
            ▼      HTTP Request
      Webhook Response (Update CRM)
            │             │
            └──────┬──────┘
                   ▼
                  End
```

---

## Nodes Used

* Start (Webhook)
* JSON
* Set Variable
* Database Query
* Chat Model
* Prompt Template
* AI Agent
* Output Parser
* If
* HTTP Request
* Wait
* Database Update
* Webhook Response
* End

---

# 2. Customer Support RAG Chatbot

```text
                  Start (Chat Input)
                         │
                         ▼
                    Set Variable
                         │
                         ▼
                    Read File
                         │
                         ▼
                  Text Splitter
                         │
                         ▼
                    Embeddings
                         │
                         ▼
                  Vector Store
                         │
                         ▼
                     Retriever
                         │
                         ▼
                  Knowledge Base
                         │
                         ▼
                  Prompt Template
                         │
                         ▼
                    Chat Model
                         │
                         ▼
                     AI Agent
                         │
                         ▼
                   Tool Calling
                         │
                         ▼
                     MCP Tool
                         │
                         ▼
                  Output Parser
                         │
                         ▼
                         If
           (Answer confidence high?)
               ┌────────┴────────┐
             YES                NO
              │                  │
              ▼                  ▼
      Webhook Response    Human Approval
              │                  │
              ▼                  ▼
             End          Chat Model
                               │
                               ▼
                            AI Agent
                               │
                               ▼
                         Output Parser
                               │
                               ▼
                       Webhook Response
                               │
                               ▼
                              End
```

---

## Nodes Used

* Start (Chat Input)
* Set Variable
* Read File *(document ingestion / initial indexing)*
* Text Splitter
* Embeddings
* Vector Store
* Retriever
* Knowledge Base
* Prompt Template
* Chat Model
* AI Agent
* Tool Calling
* MCP Tool
* Output Parser
* If
* Human Approval
* Webhook Response
* End

---

### In production, the RAG workflow is typically split into **two workflows**:

#### 1. Knowledge Ingestion Workflow (runs when documents are uploaded)

```text
Start (File Upload)
      ↓
Read File
      ↓
Text Splitter
      ↓
Embeddings
      ↓
Vector Store
      ↓
Knowledge Base
      ↓
End
```

#### 2. Customer Chat Workflow (runs for every user question)

```text
Start (Chat Input)
      ↓
Set Variable
      ↓
Retriever
      ↓
Knowledge Base
      ↓
Prompt Template
      ↓
Chat Model
      ↓
AI Agent
      ↓
Tool Calling
      ↓
MCP Tool
      ↓
Output Parser
      ↓
If (Need Human?)
   ├── Yes → Human Approval → Webhook Response → End
   └── No  → Webhook Response → End
```

This separation is how platforms like **Langflow**, **Dify**, **Flowise**, and many enterprise RAG systems are typically designed: one workflow indexes knowledge, while another answers user queries using the indexed knowledge.
