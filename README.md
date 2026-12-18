# jasp-data-demo

Example NEO JASP Python module demonstrating 0-input dataset generation, 1-input column/dataset outputs, and 2-input named-slot dataset joins.

Built on [`RensDofferhoff/jasp-sdk`](https://github.com/RensDofferhoff/jasp-sdk).

## Analyses Included
- `SimulateDataset`
- `LinearResiduals`
- `JoinDatasets`

## Installation & Testing

```bash
uv pip install git+https://github.com/RensDofferhoff/jasp-sdk.git
uv pip install git+https://github.com/RensDofferhoff/jasp-data-demo.git

# Run module test suite
pytest tests
```
