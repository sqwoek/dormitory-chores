# ER diagram

```mermaid
erDiagram
    USERS ||--o{ MEMBERSHIPS : has
    ROOMS ||--o{ MEMBERSHIPS : has
    ROOMS ||--o{ CHORES : contains
    USERS ||--o{ CHORES : creates
    MEMBERSHIPS |o--o{ CHORES : "is assigned"

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        datetime created_at
    }
    ROOMS {
        int id PK
        string name
        string join_code UK
        datetime created_at
    }
    MEMBERSHIPS {
        int id PK
        int user_id FK "unique with room_id"
        int room_id FK
        string role "manager or member"
        datetime joined_at
    }
    CHORES {
        int id PK
        int room_id FK
        string title
        text description "nullable"
        int assignee_id FK "nullable; with room_id references memberships"
        int created_by_id FK
        bool is_completed
        datetime completed_at "nullable"
        datetime created_at
        datetime updated_at
    }
```
