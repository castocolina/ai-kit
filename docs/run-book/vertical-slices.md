<!-- ai-kit:runbook topic=vertical-slices sha256=c5dda9e45579a1534df884682ee0ebf04fccff0896eb5705516a49697180c2ec -->
# Vertical slices

Build each feature as one thin slice. Point the generated rule at docs/run-book/vertical-slices.md.

## mocks

Role: ui_lens. A person can click through the slice before any backend exists.

## front

Role: ui_lens. The visible surface of the slice.

## backend

Role: edit_lens. The behavior behind the surface.

## database

Role: edit_lens. The stored state the slice needs, and nothing else.

## real data

Role: review_lens. Replace stand-ins with data the project actually keeps.

## security

Role: review_lens. Check the slice for secrets, access and unsafe writes.

## infrastructure

Role: edit_lens. The smallest deploy that makes the slice reachable.

## observability

Role: review_lens. Enough logs or metrics to see the slice fail.

## accessibility

Role: ui_lens. A person using assistive technology can complete the slice.

## Visible at the end of phase 1

A UI phase-one result is a deployed mockup on minimal infrastructure.
An API phase-one result is a service contract and a JSON sample validated by a schema or OpenAPI.
A stage with no discovered skill stays unfilled and is labeled missing.
