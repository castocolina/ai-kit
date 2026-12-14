# Quick fix: old classifier client

1. Check the classifier entry, reference guidance, and existing skill test.
2. Add a failing assertion, then handle the known old-client `ladder` error before probing or generic fallback, without retries or switching providers; distinguish invalid input.
3. Run the relevant test through the project runner and report verification and limitations. Do not commit or distribute.
