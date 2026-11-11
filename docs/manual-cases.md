# Selected design examples

Every example starts with an independent synthetic identity. Expected behaviour is defined in lab-rules.md, not an external work document.

| Risk / technique | Data and action | Independent expectation |
| --- | --- | --- |
| Duplicate debit / state transition | Two missing sessions, balance 5; request credits twice | 201 then 200, balance 3, one grant |
| Temporary entitlement / boundaries | Issue 48h preview at T0; inspect +172799/+172800/+172801 seconds | Access before boundary, history/no access at and after |
| Type partition / negative API | qty null/true/1.5/"2"/"abc"/0/−1/11 | 422 and complete before/after state equality |
| False versus zero / data semantics | Attribute false/null/0/true/string | Only false/null excluded in eligible display positions |
| Concurrent reservation / barrier | Same identity, one available unit, two clients | One 201/one 409, one ticket/grant/outbox pair, balance 0 |
| Failure atomicity / SQL | Outbox trigger rejects insert during reservation | Generic 500; original balance and no partial ledger effects |
| Lost response / recovery | Checkout commits, response is dropped, UI retries with the same key | One order/ticket, recoverable error then success |
| Context / mobile | Single-workshop tab, quantity 3, Plus €800, pinned checkout | Correct item/option/qty and €2400 total |
| Keyboard / accessibility | Open chooser; Tab/Shift+Tab/Escape; arrow/Home tabs | Focus containment/return, inert background and corresponding visible panel |
| Session isolation | Identical catalog IDs in A/B; mutate A and retry anonymously | Only A changes; B preserved; anonymous write 401 |

Automation links and execution status are separate in traceability and verification.
