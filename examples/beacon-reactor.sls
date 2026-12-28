# Master reactor template. Install only after reviewing exact target and state.
# Event data is deliberately unused. This requests a fixed read-only preview.
synthetic-file-preview:
  local.state.apply:
    - tgt: fixture-only
    - tgt_type: list
    - arg:
      - fixture
    - kwarg:
        test: true
