# Explore uses before a buyer posts demand

This is an opt-in, synthetic development exercise. All inputs in
[the example](application-discovery.json) are invented. The steps and requested
evidence illustrate questions for a reviewer. They do not establish suitability.

1. Use an isolated loopback app with `catalogue_development_tenant` set to the
   synthetic organization. No AI provider, buyer account or demand is needed.
2. With `knowledge:write`, POST each object in the example array individually to
   `/v1/knowledge/entries`. The first response's `data.record_id` identifies the
   material. These writes create revisions. Repeating them makes the previous
   material ID stale.
3. With `knowledge:read`, GET `/v1/knowledge/materials/{record_id}/applications`.
   Alternatively run `uv run --locked --extra dev pytest -q tests/test_application_discovery.py`
   for the same journey against disposable SQLite.

| Synthetic use | Screen | Reviewer's next step |
| --- | --- | --- |
| Carbon processor intake | INVESTIGATE | Obtain processor criteria and batch evidence. |
| Roasting feasibility study | MISSING_INPUT | Establish sorting condition before investigating further. |
| Baled straw intake | CONFLICT | Exclude this profile because both input identity and form differ. |

Only the latest synthetic records in the same tenant and family participate.
Results are in entry ID order, with at most 100 application records scanned.
Check `coverage` for truncation and absent or invalid profiles. Empty results
say nothing about availability outside this catalogue.

To add a use, supply an APPLICATION record with the same family and a
`content.discovery_v1` object. Specify input subfamily, processing steps
(an empty list means direct use), and at least one evidence question.
Optional grade, physical form and material condition are exact input codes.
Omitted constraints are unexamined. Conflicts take precedence over missing
fields. Only those four attributes are compared. No process simulation,
evidence validation, recipient discovery, commercial ranking or approval
occurs. All results require human review and stay outside Core feasibility.
