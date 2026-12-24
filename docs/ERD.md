# Entity Relationship Diagram

```mermaid
erDiagram
    TASKS ||--o{ IDEMPOTENCY_KEYS : "is referenced by"
    TASKS {
        UUID id PK
        STRING title
        STRING description
        BOOL completed
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }
    IDEMPOTENCY_KEYS {
        STRING idempotency_key PK
        UUID task_id FK
        TIMESTAMPTZ created_at
    }
```

`tasks` is the application entity. `idempotency_keys` stores client request keys and references the task created by the original request. A primary key on `idempotency_key` prevents duplicate key records. The UUID task key avoids requiring a single sequential integer allocator across nodes. Secondary indexes support common task listing and status-filtering queries.
