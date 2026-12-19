# Data science workflow

[Open the workflow diagram as a PNG](../reports/figures/data_science_workflow.png)

[System architecture](../README.md#system-architecture) describes the running components. This diagram shows how the evidence was produced.

```mermaid
flowchart TD
    A[Verify dataset digest and 21 columns] --> B[Validate service rules and missing totals]
    B --> C[Stratify by churn and rank hashed account keys]
    C --> D[Development 5634]
    C --> H[Reserve 1409 accounts]
    D --> E[Explore patterns and reconcile SQL aggregates]
    D --> F[Fit transformations within five training folds]
    F --> G[Rank 31 configurations by mean AP]
    G --> I[Choose cutoff using out-of-fold cost]
    I --> J[Lock XGBoost and cutoff 0.23]
    J --> K[Refit on all development accounts]
    K --> L[Score reserved predictors]
    H --> R[Reserved predictors]
    R --> L
    H --> S[Reserved outcomes]
    S --> M[Evaluate and audit subgroup errors]
    L --> M
    L --> N[Explain scores and rank by exposed billing]
    N --> O[Simulate outreach scenarios]
    K --> P[Track release and development drift baseline]
    P --> Q[Reload and verify predictions through API]
```

The reserved outcomes support evaluation and retrospective auditing. They never determine the model, cutoff or queue order. The training workflow should be repeated with a new, time-ordered evaluation set before operational use.

