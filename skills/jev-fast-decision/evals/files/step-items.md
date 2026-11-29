# Decision steps for the evals

## Step A: export job settings (one screen call, items in this input order)
- q-retry (choice, criteria three and five): 3 retries, or 5 retries
- q-cache (choice, criteria keep and drop): keep the response cache, or drop it
- q-naming (choice, criteria export_v2 and export_next): name the module export_v2, or export_next

## Step B: release hygiene (one screen call, items in this input order)
- b1 (choice, criteria pin and float): pin the tool version, or float it
- b2 (choice, criteria split and single): split the parser module, or keep one file
- b3 (noul): is the old feature flag still read anywhere?

## Step C: docs pass (one screen call, items in this input order)
- c1 (choice, criteria link and skip): link the guide from the README, or not
- c2 (noul): does the changelog need a new entry?

## Locked decisions
- Step A: the module is named export_v2; the published import path already uses that name.
