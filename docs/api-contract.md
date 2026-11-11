# API contract

Machine-readable shapes are in openapi.json. This contract belongs only to the fictional lab.

- Reserve a workshop: 201 once; 409 already reserved/full/retired; 403 insufficient or uncovered Pass/topic/option; 422 invalid body/option; 404 unknown workshop. One ticket/grant and one CRM/email intent commit together.
- Resource grant: 201 initially, 200 safe replay; credits debit only missing sessions. A preview is 48h and cannot be renewed for the same resource. Unknown mode is 422, unavailable resource 409, insufficient entitlement 403.
- Checkout: 201 new order; identical-key replay 200; changed-body key reuse 409. Quantity is strictly integer 1–10; omitted=1. Unknown IDs/options are 422; forbidden route 403; unavailable workshop 409. Total is integer demo EUR.
- Saved items: add 201 or repeated 200; removal 204 even if absent. Unknown item 422.
- Lead: valid synthetic fields create a local intent with 201; invalid fields return 422 errors; non-object JSON returns 422 error. No provider is contacted.

401 applies to missing/invalid sid. Unexpected persistence failure returns a generic JSON 500 and rolls back. Checkout keys are 1–128 ASCII letters/digits/underscore/hyphen and scoped to the identity. A Pass purchase with a ticket option requires its workshop context; only an included option is valid.

Test-only routes seed scenario data, expose own identity's state and set its business clock. The demo launcher explicitly enables them. Trusted fixture input is not a public configuration API.
