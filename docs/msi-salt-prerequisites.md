# Bounded MSI Salt prerequisite evidence

An isolated Debian 13.8 Packer/Vagrant guest passed reviewed EF Salt
prerequisite application and zero-change repeat. The bootstrap preserves a
unique master identity using the installed Salt version's stable master ID
and restrictive key modes. The owned guest was removed.

In a separate three-guest attempt, the first two guests passed reviewed
application, scoped inventory and repeat convergence. The third returned
Salt transport exit 1 before a structured result. An isolated third-worker
apply subsequently passed, but its acceptance harness incorrectly expected
three inventory additions. That assertion was corrected. The original
transport failure remains unclassified.

Cleanup returned inventory to its baseline and preserved the original
VirtualBox registrations. These results do not establish Kubernetes
workload, rescheduling, beacon or autonomous recovery success.

## Subsequent bounded K3s run

The reviewed three-node Vagrant run converged all three Salt states and
verified native Salt connectivity. A service beacon triggered a reactor
repair. After one worker was powered off, Kubernetes rescheduled its workload
and the controller watchdog issued a reviewed start. The worker rejoined
and all three Salt previews converged.

Independent HTTP probes recorded 41 correct responses and 32 URL errors.
The probe traversed the controller node's NodePort, so this run does not
establish uninterrupted availability or symmetric recovery of both workers.
The exact cause of each URL error was not captured. A follow-up should
record sanitized error classes and compare independent service paths and
both worker outages. Owned guests were removed and inventory returned to
baseline.
