## States
| State | GitHub label | Terminal? |
|-------|--------------|-----------|
| proposed | `agent:proposed` | No |
| queued | `agent:ready` | No |
| claimed | `agent:in-progress` | No |
| implementing | `agent:in-progress` | No |
| gating | `agent:in-progress` | No |
| fixing | `agent:in-progress` | No |
| pr_open | `agent:review` | Yes, terminal for the run |
| needs_human | `agent:needs-human` | Yes, terminal for the run |

Labels in the transition table and hard rules drop the `agent:` prefix (for example, `ready` means `agent:ready`).

## Diagram
```mermaid
stateDiagram-v2
    [*] --> proposed
proposed --> queued: human promotes (proposed to ready)
queued --> claimed: dispatcher claims (oldest ready, concurrency below cap)
claimed --> implementing: worker begins
implementing --> gating: worker commits (SHA recorded)
implementing --> needs_human: worker attempts exhausted (N) and no commit
implementing --> implementing: worker fails to commit, attempts remain
gating --> pr_open: gate exits 0
gating --> fixing: gate fails, fixer attempts remain (M)
gating --> needs_human: gate fails, fixer attempts exhausted
fixing --> gating: fixer commits (SHA recorded)
fixing --> needs_human: fixer commits nothing or fix attempts exhausted
claimed --> queued: orphan recovery (cleanup, release, re-queue)
implementing --> queued: orphan recovery
gating --> queued: orphan recovery
fixing --> queued: orphan recovery
claimed --> needs_human: orphan, claim unrecoverable
implementing --> needs_human: orphan, claim unrecoverable
gating --> needs_human: orphan, claim unrecoverable
fixing --> needs_human: orphan, claim unrecoverable
pr_open --> [*]
needs_human --> [*]
```
    
## Transition Table
    
| # | From | To | Trigger | Side effects / labels |
|---|------|----|---------|-----------------------|
| 1 | proposed | queued | Human promotes the issue | Label `proposed` removed, `ready` added; run not yet created |
| 2 | queued | claimed | Dispatcher picks the oldest queued issue, concurrency cap not exceeded | Create SQLite run record; label `ready` → `in-progress`; comment run ID; claim is idempotent (if the issue is already `in-progress`, no-op) |
| 3 | claimed | implementing | Worker step begins | Record transition; worktree is created before this |
| 4 | implementing | gating | Worker commits (SHA recorded) | Record transition |
| 5 | implementing | implementing | Worker fails to commit but attempts remain | Count attempt; re-prompt worker |
| 6 | implementing | needs_human | Worker attempts exhausted (N) and no usable commit | See transition 12 |
| 7 | gating | pr_open | Gate exits 0 | Push branch; open PR linked to issue with summary + gate results; label `in-progress` → `review` |
| 8 | gating | fixing | Gate fails and fix attempts remain (M) | Record failure summary + base SHA; record fixer start |
| 9 | gating | needs_human | Gate fails and fix attempts exhausted | See transition 12 |
| 10 | fixing | gating | Fixer commits successfully | Record fixer SHA; re-run gate |
| 11 | fixing | needs_human | Fixer produces no commit or attempts exhausted | See transition 12 |
| 12 | any active state | needs_human | Terminal failure or handoff | Comment last failure summary; label → `needs-human`; release claim; clean up worktree; record outcome |
| 13 | any active state | queued | Orphan detected on startup / crash cleanup | Remove worktree; mark run orphaned; label `in-progress` → `ready` (or `needs-human` if claim was already released/unrecoverable); record transition; never leave an issue stuck |


## Hard rules
- Illegal transitions are rejected by the run-state store (T1.5) before side effects happen.
- queued -> claimed (transition 2) is the only transition that may create a run record and claim the issue. Everything else happens under an existing run.
- pr_open and needs_human are terminal. Re-running an issue requires a human to re-promote it or a new run to be created.
- Orphan recovery never auto-resumes an in-flight worker step. It releases the claim and either re-queues or hands off; it never reports the issue as "done".
