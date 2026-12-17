# Contributing

Contributions are welcome. Before submitting a change:

1. Preserve existing API endpoints and model paths.
2. Do not commit secrets, databases, generated uploads, or private datasets.
3. Do not commit model checkpoints unless they are intentionally selected as required runtime assets.
4. Run focused backend tests and the frontend build.
5. Document architecture or setup changes in the relevant README or `docs/` file.

## Backend validation

```bash
cd backend
python -m pytest tests
```

## Frontend validation

```bash
cd frontend
npm run build
```
