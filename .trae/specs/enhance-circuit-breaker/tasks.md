# Tasks
- [x] Task 1: Enhance CircuitBreaker Implementation in `common_core/resilience.py`.
  - [x] SubTask 1.1: Add `half_open_sample_count` to `__init__` (default=1).
  - [x] SubTask 1.2: Update `allow_request` logic to use `half_open_sample_count`.
  - [x] SubTask 1.3: Update `call` logic to correctly handle failures in `HALF_OPEN` state (reset timer).
- [x] Task 2: Verify Independence and Update Tests in `tests/test_resilience.py`.
  - [x] SubTask 2.1: Add test for `half_open_sample_count` behavior.
  - [x] SubTask 2.2: Add test confirming that two different `CircuitBreaker` instances operate independently.
