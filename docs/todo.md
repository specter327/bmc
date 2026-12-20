# TODO

## Task integrity and work verification

- [ ] Implement mechanisms to independently verify task execution and reported results, preventing BMC-S workers from claiming tasks and submitting falsified results to inflate their recorded operations. This is particularly important because the payment model is based on the quantity of work performed. Verification must establish that the claimed work was actually completed and that the submitted result is consistent with the task's expected outcome.

## BMC-S persistence mechanisms

- [ ] Define and implement an execution-persistence mechanism for BMC-S on GNU/Linux.
- [ ] Define and implement an execution-persistence mechanism for BMC-S on Termux.
- [ ] Define and implement a connection-persistence mechanism for BMC-S to maintain or restore its connection with the configured BMC-O.
