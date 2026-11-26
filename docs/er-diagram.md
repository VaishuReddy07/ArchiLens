# ArchiLens data model

```mermaid
erDiagram
    APPLICATIONS ||--o{ PROCESS_APPLICATIONS : supports
    BUSINESS_PROCESSES ||--o{ PROCESS_APPLICATIONS : maps
    BUSINESS_PROCESSES ||--o{ PROCESS_DATA_OBJECTS : uses
    DATA_OBJECTS ||--o{ PROCESS_DATA_OBJECTS : maps
    APPLICATIONS ||--o{ DATA_OBJECTS : system_of_record
    APPLICATIONS {
      string application_id PK
      string name
      string owner
      string criticality
      string lifecycle
    }
    BUSINESS_PROCESSES {
      string process_id PK
      string name
      string owner
      string criticality
    }
    DATA_OBJECTS {
      string data_object_id PK
      string name
      string owner
      string sensitivity
      string system_of_record FK
    }
    PROCESS_APPLICATIONS {
      string process_id FK
      string application_id FK
      string relationship
    }
    PROCESS_DATA_OBJECTS {
      string process_id FK
      string data_object_id FK
      string relationship
    }
```

Mapping tables implement many-to-many relationships. CSV files in `data/` are a portable starter dataset; headers are required for uploaded tables.
