# Bounded weighted routing acceptance

An isolated Salt-SSH lab used one HAProxy and two Nginx backends with
3:1 weights. The first verified rebuild took 99.4 seconds from replacement
start to HTTP verification. A later run recorded 73.57 seconds to its
post-rebuild sample. These timings describe different runs, not a
guaranteed recovery objective.

The first run returned 60/20 requests when healthy, 80/0 with one backend
stopped, and 60/20 after service recovery and after rebuilding the backend
with a new disk and SSH identity. Correlated logs matched those samples.
Salt repeat previews converged. A later run returned 58/22 immediately
after rebuild. Its continuous probe evidence was not collected successfully.

These were bounded samples. Bidirectional sustained traffic, availability
throughout replacement, and a redundant load balancer remain unverified.
Kubernetes workload and worker recovery acceptance also remain unverified.
