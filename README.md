# VPS Provisioning Engine

A dependency-free Python proof of concept for transactional resource reservation and recovery from ambiguous VM creation outcomes.

## Quick start

```bash
python demo.py --mode timeout
python -m unittest -v
```

Other modes: `normal`, `error`, `duplicate`. Use a fresh `--db` filename for independent runs.

```bash
docker build -t vps-demo .
docker run --rm vps-demo --mode timeout
```

## Architecture

```mermaid
flowchart TD
 A[Order with idempotency key] --> B[Atomic balance and IP reservation]
 B --> C[Simulated VM creation]
 C --> D{Outcome}
 D -->|Confirmed| E[Activate order]
 D -->|Timeout| F[Reconcile by stable VM identifier]
 F --> E
 D -->|Confirmed failure| G[Release IP and refund]
```

## Verified scenarios

| Test | Expected outcome |
|---|---|
| Lost acknowledgement | Retry finds existing VM without another charge |
| Confirmed failure | Funds and IP released |
| Concurrent duplicate orders | One reservation and one VM |
| Concurrent distinct orders | Unique IP allocations |

Amounts are integer cents. SQLite serializes writers using BEGIN IMMEDIATE; uniqueness constraints protect IP ownership and VM identifiers.

## Scope and limitations

This is a CLI proof of concept, not a production hosting system. Proxmox is simulated in the same SQLite database; there is no actual API connection, web UI, worker queue, payment provider, authentication or node capacity scheduler. Funds are deducted from available balance on reservation and refunded on confirmed failure; this is not a full financial ledger.

Production implementation should use PostgreSQL, durable operation identifiers, independent reconciliation, authenticated Proxmox integration, a persistent worker/outbox and node capacity tracking. No production-grade exactly-once guarantee is claimed.
