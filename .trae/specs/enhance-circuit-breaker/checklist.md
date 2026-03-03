* [x] `CircuitBreaker` accepts `half_open_sample_count` (default 1).

* [x] Failure in `HALF_OPEN` state resets `last_failure_time` and keeps circuit `OPEN`.

* [x] Tests confirm that `half_open_sample_count` works as expected.

* [x] Tests confirm that multiple `CircuitBreaker` instances are independent.

