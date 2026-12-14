# Quick task

Copy the area-testing suite and replace the fragile runner timing assertions in the specified test with deterministic synchronization against the generated runner. Preserve changed-file selection and exact CPU-share caps, and verify that the worker budget controls parallel batches and serial work never overlaps.

Run the focused test from the copy with temporary artifacts confined to this directory and cleaned up. Check that only the requested test and its unused timing helper differ from the source.
