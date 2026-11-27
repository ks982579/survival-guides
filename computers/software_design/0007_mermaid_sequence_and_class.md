# Mermaid Sequence and Class Diagrams

Syntax for sequence and class diagrams, plus short state, ER, and C4 examples. Where Mermaid renders and the flowchart syntax are in [Mermaid Diagrams](0006_mermaid.md).

## Sequence diagram

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant F as Front-End
    participant B as Back-End
    U->>F: Click Register
    F->>+B: POST /register
    alt success
        B-->>F: 201 Created
        F-->>U: Show success
    else validation error
        B-->>F: 400 Bad Request
        F-->>U: Show errors
    end
    B->>-B: Log result
    loop every field
        F->>F: Validate
    end
    Note over F,B: HTTPS only
    F-)B: Send analytics (async)
```

| Syntax | Means |
|---|---|
| `participant B as Back-End` | Box with id `B`, label `Back-End`. Order of declaration = order on screen |
| `actor U as User` | Stick figure instead of a box |
| `->>` / `-->>` | Solid / dotted line with arrowhead (call / return) |
| `->` / `-->` | Solid / dotted line, no arrowhead |
| `-x` / `--x` | Line ending in a cross |
| `-)` / `--)` | Open arrowhead: async message |
| `A->>+B` | Message, then **activate the receiver** `B` |
| `B-->>-A` | Message, then **deactivate the sender** `B` |
| `alt` ... `else` ... `end` | Alternatives |
| `opt`, `loop`, `par ... and ...`, `critical`, `break` | Optional, repeat, parallel, critical region, stop |
| `Note right of A: text`, `Note over A,B: text` | Notes |
| `autonumber` | Number every message |

`end` as message text can also break a sequence diagram. Wrap it: `(end)`, `[end]`, or `"end"`.

## Class diagram

```mermaid
classDiagram
    class Stream {
        <<abstract>>
        +Read(byte[] buffer, int offset, int count)* int
        +Write(byte[] buffer, int offset, int count)* void
        +long Length
    }
    class IDisposable {
        <<interface>>
        +Dispose() void
    }
    class BufferedStream {
        -Stream _stream
        +BufferedStream(Stream stream)
    }
    class File {
        +OpenRead(string path)$ FileStream
    }
    IDisposable <|.. Stream
    Stream <|-- FileStream
    Stream <|-- BufferedStream
    BufferedStream o-- Stream : wraps
    File ..> FileStream : creates
    Customer "1" --> "*" Order
    Order *-- "1..*" OrderLine
    List~Order~ -- Customer
```

| Syntax | Means |
|---|---|
| `+` `-` `#` `~` | Public, private, protected, package/internal |
| `Method() int` | Return type after the parentheses |
| Member with `()` | Method. Without: attribute |
| `Method()*` / `Method()$` | Abstract / static |
| `<<interface>>`, `<<abstract>>` | Annotation, inside the class body or on its own line |
| `List~T~` | Generic type `List<T>`. No commas inside: `Dictionary~K,V~` is not supported |
| `"1" --> "*"` | Cardinality labels |

| Arrow | Relationship | C# meaning |
|---|---|---|
| `<\|--` | Inheritance | `class FileStream : Stream` |
| `<\|..` | Realization | Implements an interface |
| `*--` | Composition | Owns the part; part dies with it |
| `o--` | Aggregation | Has a part that can live alone |
| `-->` | Association | Holds a reference |
| `..>` | Dependency | Uses it (parameter, local) |
| `--`, `..` | Link, solid or dashed | No meaning implied |

In a table cell the `|` must be escaped; in a diagram it is just `<|--`.

## Other types, briefly

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted : submit
    Submitted --> Approved : approve
    Submitted --> Draft : reject
    Approved --> [*]
```

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ ORDER_LINE : contains
    PRODUCT ||--o{ ORDER_LINE : "appears in"
    CUSTOMER {
        string CustomerId PK
        string CompanyName
    }
```

| Left | Right | Means |
|---|---|---|
| `\|o` | `o\|` | Zero or one |
| `\|\|` | `\|\|` | Exactly one |
| `}o` | `o{` | Zero or more |
| `}\|` | `\|{` | One or more |

Each marker sits at its entity's end: `CUSTOMER ||--o{ ORDER` reads "one customer places zero or more orders". Keys go after the attribute: `PK`, `FK`, `UK`.

```mermaid
C4Container
    title Shop: containers
    Person(customer, "Customer")
    System_Boundary(shop, "Shop") {
        Container(web, "Shop.Web", "ASP.NET Core", "Minimal API")
        ContainerDb(db, "Database", "SQL Server", "Users and orders")
    }
    Rel(customer, web, "Uses", "HTTPS")
    Rel(web, db, "Reads and writes", "EF Core")
```

C4 parameters: `Container(alias, label, technology, description)`, `Rel(from, to, label, technology)`. Syntax follows C4-PlantUML.

## Questions

> [!question]
> How do you show inheritance in a Mermaid class diagram?

> [!answer]-
> `Base <|-- Derived`, for example `Stream <|-- FileStream`. Interface implementation (realization) uses a dashed line: `IDisposable <|.. Stream`.

> [!question]
> What do `->>+` and `-->>-` do in a sequence diagram?

> [!answer]-
> `A->>+B` sends a message and activates the receiver `B`. `B-->>-A` sends a message and deactivates the sender `B`.

> [!question]
> What does `CUSTOMER ||--o{ ORDER : places` say?

> [!answer]-
> Each marker sits at its entity's end: exactly one customer (`||`) places zero or more orders (`o{`).

## Sources

- [Sequence diagrams](https://mermaid.js.org/syntax/sequenceDiagram.html) (arrow table, activation with `+`/`-`, `actor`, blocks, notes, `autonumber`, `end` warning)
- [Class diagrams](https://mermaid.js.org/syntax/classDiagram.html) (relationships, visibility, `*` and `$`, annotations, return types, generics with `~`, no commas in generics, cardinality)
- [C4 diagrams](https://mermaid.js.org/syntax/c4.html) (diagram keywords, parameter order, C4-PlantUML compatibility)
- [Entity relationship diagrams](https://mermaid.js.org/syntax/entityRelationshipDiagram.html) (cardinality markers, `PK`/`FK`/`UK`)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 6: class diagram pp. 271–273, exercise 6.3 q. 5 p. 276; ch. 18: sequence diagrams pp. 706–709 (syntax Table 18.6 p. 706, arrows p. 708); other types, exercise 18.1 p. 710.
- Every diagram on this page rendered without errors with Mermaid CLI 12.2.0 (Mermaid 12.3.0) on Linux x64. Not checked in Obsidian itself.
