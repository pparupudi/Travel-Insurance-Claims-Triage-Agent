# Travel Insurance Claims Triage Agent: claims data in SQLite

Loads the SafeJourney travel-insurance claims data (`data/*.json`) into a SQLite database that the claims triage agent can query.

## Architecture

```mermaid
flowchart LR
    DATA["data/*.json"] --> LOAD["database.py<br/>parameterised inserts<br/>ISO dates, re-runnable"]
    LOAD --> C

    subgraph DB["claims.db"]
        C[customers] --> P[policies]
        P --> PE[policy_exclusions]
        C --> H[claim_history]
        C --> CL[claims]
        P --> CL
        CL --> CD[claim_documents]
    end
```

- One table per file, each with a primary key and a foreign key to its parent.
- List fields go into child tables, one row per item: `exclusions` into `policy_exclusions` and `documents` into `claim_documents`.
- Dates are stored as ISO text (`YYYY-MM-DD`), and every insert is parameterised.

## Project structure

```
database.py   build claims.db from data/*.json
data/         customers, policies, claim history, test claims
forms/        claim form PDFs
```

## How to run

Uses only the Python standard library.

```bash
python database.py    # or: uv run python database.py
```

## Results

Running the loader again gives the same counts.

| Table | Rows |
|---|---|
| customers | 50 |
| policies | 50 |
| policy_exclusions | 250 |
| claim_history | 46 |
| claims | 11 |
| claim_documents | 17 |
