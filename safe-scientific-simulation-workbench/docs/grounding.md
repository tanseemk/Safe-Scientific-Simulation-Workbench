# Prompt grounding

Parser-produced candidates are checked against numbers in the request before
they can be minted as `ValidatedSettings`.

The checker extracts decimal and scientific notation, ignores digits attached
to identifiers such as `x0`, and treats `zero`, `none`, `rest`, `stationary`,
`undamped`, `unloaded`, plus small number words as numeric evidence.

A field is grounded when a request number matches its value, or matches the
same quantity after allowed-unit conversion. Ungrounded fields produce
`UNGROUNDED_VALUE` with `clarify` disposition.

Limitations:

- It cannot prove that the right number belongs to the right field. Swapping
  the mass and stiffness numbers can pass when both values are otherwise legal.
- It cannot distinguish a wrong unit within the allowed set for a field.
  For example, 500 g read as 500 kg is not reliably caught.
- Unit confirmation is separated from value grounding; the Phase 2 unit check
  is not enabled.

`/api/validate` and `/api/run` intentionally do not apply request grounding:
the UI confirmation or explicit edited value is the human review boundary.
