# Using the engine

```python
from engine.core.types import DataType, VariableKind
from engine.scenarios.manager import ScenarioManager
from engine.serialization.snapshot import Snapshot
from engine.simulation.runner import Simulator, replay
from engine.variables.models import Variable

# 1. Variables  2. Formulas (on derived variables)
cash = Variable(
    name="Cash",
    slug="cash",
    data_type=DataType.FLOAT,
    kind=VariableKind.FIXED,
    initial_value=1000,
)
costs = Variable(
    name="Costs",
    slug="costs",
    data_type=DataType.FLOAT,
    kind=VariableKind.DECISION,
    initial_value=100,
    minimum=0,
)
runway = Variable(
    name="Runway",
    slug="runway",
    data_type=DataType.FLOAT,
    kind=VariableKind.DERIVED,
    formula="cash / costs",
    undefined_on_zero_division=True,
)

# 3. Baseline
manager = ScenarioManager("my-project", [cash, costs, runway])
baseline = manager.create_baseline()

# 4. Branches  5. Overrides
lean = manager.create_child(baseline.id, "Lean", {"costs": 50})
frozen = manager.clone(lean.id, "Frozen")
frozen = manager.update(frozen.id, {"costs": 0})

# 6. Run  7. Read
simulator = Simulator(manager)
result = simulator.run(lean)
assert result.outputs["runway"] == 20
assert result.status == "success"
assert simulator.run(frozen).outputs["runway"] is None

# 8. Serialize and replay
text = result.snapshot.to_json()
assert replay(Snapshot.from_json(text)).outputs == result.outputs
```
