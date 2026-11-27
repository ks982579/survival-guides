# Software Architecture

Software vs solution architecture, the common architecture styles, Domain-Driven Design, and CQRS. Clean Architecture has its own page: [Clean Architecture](0005_clean_architecture.md).

## Software vs solution architecture

| | Software architecture | Solution architecture |
|---|---|---|
| Scope | One software system's structure and design | The whole answer to a business problem: software, hardware, people, processes |
| Decides | Tech stack, patterns, components and modules, data design, how the system talks to others | Requirements, technology and vendor choice, integration, infrastructure, security, cost, compliance (e.g. GDPR), disaster recovery |
| Focus | Technical: quality attributes such as performance, security, maintainability | Business: fit with goals, budget, timeline, stakeholders |

In small teams one person often does both.

**Quality attributes** are non-functional requirements: scalability, reliability, availability, security, performance.

## Layers vs tiers

| Term | Means |
|---|---|
| **Layer** | Logical separation inside the code (UI, business logic, data access) |
| **Tier** | Physical separation: a separate server or process |

An N-layer app often runs on one tier.

## Architecture styles

A style is a family of architectures with shared constraints. "—": the sources checked name no specific cost. Styles mix: one system can be a modular monolith with event-driven parts.

| Style | Shape | Fits | Costs |
|---|---|---|---|
| **Monolith** | One deployable unit (may still have several projects) | Small or new apps; simple deploy | Scaling one part scales everything; every change redeploys all |
| **Modular monolith** | One deployable unit, split into loosely coupled modules by business area | Growing apps that want boundaries without distributing them | — |
| **Layered (N-layer, N-tier)** | Presentation → business logic → data access; each layer calls the one below | Traditional enterprise apps | Business logic depends on data access ([fixed by Clean Architecture](0005_clean_architecture.md#why-not-plain-layers)) |
| **Microservices** | Small autonomous services, each owns its data, deployed independently | Complex domains, many teams, frequent releases | Distributed-system complexity: network calls, eventual consistency |
| **Service-oriented (SOA)** | Reusable services shared across an organisation | Integrating disparate systems; reuse across the organisation | — |
| **Event-driven (EDA)** | Producers publish events; consumers react; a broker decouples them | Real-time, IoT, bursty traffic | Delivery guarantees, ordering, eventual consistency |
| **Serverless** | The cloud provider runs your functions and manages servers | Some workloads: cost-efficient, scales with load | — |
| **Clean / Onion / Hexagonal** | Business core in the middle; infrastructure depends on it | Apps that grow in size and complexity | Can be overkill for small projects |
| **Vertical slice** | Code grouped by feature, through all layers | Delivering complete features one at a time | — |

Hexagonal Architecture is also called **Ports and Adapters**. Martin's Clean Architecture post presents itself as an attempt to integrate Hexagonal, Onion, and similar architectures into one idea.

## Domain-Driven Design (DDD)

An approach, not an architecture: developers and domain experts build a shared model of the business, and the code follows that model.

| Term | Means |
|---|---|
| **Domain model** | Code that reflects the business concepts and rules |
| **Bounded context** | A part of the system with its own model and names, and ideally its own data store |
| **Aggregate** | A group of entities changed as one unit |

Bounded contexts map closely to microservices.

## CQRS

**Command Query Responsibility Segregation** splits the model that **writes** (commands) from the model that **reads** (queries).

It grows out of **Command-Query Separation (CQS)**, from Bertrand Meyer (Eiffel): a method is either a command that changes state or a query that returns data, not both.

| | Command side | Query side |
|---|---|---|
| Does | Changes state ("Book hotel room") | Returns data, never changes it |
| Model | Domain logic and validation | DTOs or projections, no domain logic |
| Optimised for | Consistency of writes | Fast reads |

| Variant | Data stores | Trade-off |
|---|---|---|
| Basic | One database, two models | Clearer code; no sync problem |
| Advanced | Separate read and write stores | Scale each side alone; the read side is **eventually consistent** (may show stale data) |

- Separate databases are **not** required.
- Use it for complex domains, read-heavy loads, task-based UIs.
- Avoid it when the domain is simple and plain CRUD is enough.

## Questions

> [!question]
> What is the difference between software architecture and solution architecture?

> [!answer]-
> Software architecture is the structure and design of one software system (stack, patterns, components, data). Solution architecture is broader: it fits software, hardware, people and processes to a business problem, including cost, integration, compliance and vendors.

> [!question]
> Layer vs tier?

> [!answer]-
> A layer is a logical separation in code. A tier is a physical one: a separate process or server. An N-layer app can run on one tier.

> [!question]
> Briefly describe three architecture styles.

> [!answer]-
> Monolith: one deployable unit, simple to deploy but scales as a whole. Microservices: small autonomous services that own their data and deploy independently, at the cost of distributed-system complexity. Event-driven: producers publish events and decoupled consumers react, at the cost of ordering and eventual consistency issues.

> [!question]
> What is Domain-Driven Design?

> [!answer]-
> An approach where developers and domain experts build a shared model of the business, and the code follows it. It splits large systems into bounded contexts, each with its own model and data.

> [!question]
> What is CQRS, and does it need two databases?

> [!answer]-
> Separate models for writes (commands) and reads (queries). No: the basic form uses one database with two models. Separate stores are an option that brings eventual consistency.

## Sources

- [Common web application architectures](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/common-web-application-architectures), Microsoft Learn (monolith = single deployment unit; layers vs tiers; N-layer dependency problem; Clean/Onion/Hexagonal/Ports-and-Adapters are names for one architecture)
- [Architecture styles](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/), Azure Architecture Center (definition of a style; N-tier, microservices, event-driven; styles as constraints)
- [Architectural principles](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/architectural-principles), Microsoft Learn (bounded contexts)
- [CQRS pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs), Azure Architecture Center (commands, queries, single vs separate stores, eventual consistency, when to use and not)
- [Command–query separation](https://en.wikipedia.org/wiki/Command%E2%80%93query_separation) (Meyer, Eiffel; CQRS generalises CQS)
- [The Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html), Robert C. Martin, 2012 (integrates Hexagonal, Onion and others)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 18: software and solution architecture pp. 686–687, 694–696; concepts Table 18.1 p. 688; DDD p. 689; styles Table 18.3 pp. 690–693; CQRS pp. 693–694; exercise 18.3 p. 711.
