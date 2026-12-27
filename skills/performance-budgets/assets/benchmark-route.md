# Benchmark route

- **Scene**: (the heaviest one: most enemies, effects, draw distance)
- **Start point and camera**:
- **Path** (waypoints or recorded input file):
- **Duration**: 60–120 s
- **Seed**:
- **Settings preset and resolution**:
- **Build** (release-like; commit):
- **Reference device** (model, power mode, driver/OS version):
- **Warm-up frames to skip**:

## Runs

Save one file per run in `runs/ROUTE-DATE/run01.csv` ... `run10.csv`, then:

```bash
forjia run performance-budgets/frame_stats.py runs/ROUTE-DATE/*.csv --warmup 120 --json
```

| Date | Build | Runs | Median mean ms | Median worst 1 % ms | Pass |
|---|---|---|---|---|---|
