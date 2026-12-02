<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# Wrapping Examples

This before-and-after example illustrates how to adapt an existing
flowsheet. Its model, parameter values, and solver are examples, not
requirements for other flowsheets.

## Contents

- [Original flash flowsheet](#original-flash-flowsheet)
- [Wrapped flash flowsheet](#wrapped-flash-flowsheet)
- [What changed](#what-changed)

## Original Flash Flowsheet

```python
from pyomo.environ import ConcreteModel, SolverFactory
from pyomo.network import Arc, Port
from pyomo.core import TransformationFactory
from idaes.core import FlowsheetBlock
import idaes.logger as idaeslog
from idaes.models.properties.activity_coeff_models.BTX_activity_coeff_VLE import (
    BTXParameterBlock,
)
from idaes.models.unit_models import Flash, Valve

def build_model():
    m = ConcreteModel()
    m.fs = FlowsheetBlock(dynamic=False)
    m.fs.properties = BTXParameterBlock(
        valid_phase=("Liq", "Vap"), activity_coeff_model="Ideal", state_vars="FTPz"
    )
    m.fs.flash = Flash(property_package=m.fs.properties)
    m.fs.valve = Valve(property_package=m.fs.properties)
    m.fs.flash_to_valve = Arc(
        source=m.fs.flash.vap_outlet, destination=m.fs.valve.inlet
    )
    TransformationFactory("network.expand_arcs").apply_to(m)
    m.fs.vap_outlet = Port(extends=m.fs.flash.vap_outlet)
    m.fs.liq_outlet = Port(extends=m.fs.flash.liq_outlet)
    m.fs.valve_outlet = Port(extends=m.fs.valve.outlet)
    return m

def set_operating_conditions(m):
    m.fs.flash.inlet.flow_mol.fix(1)
    m.fs.flash.inlet.temperature.fix(368)
    m.fs.flash.inlet.pressure.fix(101325)
    m.fs.flash.inlet.mole_frac_comp[0, "benzene"].fix(0.5)
    m.fs.flash.inlet.mole_frac_comp[0, "toluene"].fix(0.5)
    m.fs.flash.heat_duty.fix(0)
    m.fs.flash.deltaP.fix(0)

def init_model(m):
    m.fs.flash.initialize(outlvl=idaeslog.INFO)

def solve(m):
    solver = SolverFactory("ipopt")
    solver.solve(m, tee=True)

if __name__ == "__main__":
    m = build_model()
    set_operating_conditions(m)
    init_model(m)
    solve(m)
```

## Wrapped Flash Flowsheet

```python
from pyomo.environ import ConcreteModel, SolverFactory
from pyomo.network import Arc, Port
from pyomo.core import TransformationFactory
from idaes.core import FlowsheetBlock
import idaes.logger as idaeslog
from idaes.models.properties.activity_coeff_models.BTX_activity_coeff_VLE import (
    BTXParameterBlock,
)
from idaes.models.unit_models import Flash, Valve

from idaes_fi import FlowsheetRunner, Steps

def build_model():
    m = ConcreteModel()
    m.fs = FlowsheetBlock(dynamic=False)
    m.fs.properties = BTXParameterBlock(
        valid_phase=("Liq", "Vap"), activity_coeff_model="Ideal", state_vars="FTPz"
    )
    m.fs.flash = Flash(property_package=m.fs.properties)
    m.fs.valve = Valve(property_package=m.fs.properties)
    m.fs.flash_to_valve = Arc(
        source=m.fs.flash.vap_outlet, destination=m.fs.valve.inlet
    )
    TransformationFactory("network.expand_arcs").apply_to(m)
    m.fs.vap_outlet = Port(extends=m.fs.flash.vap_outlet)
    m.fs.liq_outlet = Port(extends=m.fs.flash.liq_outlet)
    m.fs.valve_outlet = Port(extends=m.fs.valve.outlet)
    return m

def set_operating_conditions(m):
    m.fs.flash.inlet.flow_mol.fix(1)
    m.fs.flash.inlet.temperature.fix(368)
    m.fs.flash.inlet.pressure.fix(101325)
    m.fs.flash.inlet.mole_frac_comp[0, "benzene"].fix(0.5)
    m.fs.flash.inlet.mole_frac_comp[0, "toluene"].fix(0.5)
    m.fs.flash.heat_duty.fix(0)
    m.fs.flash.deltaP.fix(0)

def init_model(m):
    m.fs.flash.initialize(outlvl=idaeslog.INFO)

def solve(m):
    solver = SolverFactory("ipopt")
    return solver.solve(m, tee=True)

runner = FlowsheetRunner(steps=[
    Steps.build,
    Steps.set_operating_conditions,
    Steps.initialize,
    Steps.solve_initial,
])

def main(runner):
    runner.step_begin(Steps.build)
    runner.model = m = build_model()

    runner.step_begin(Steps.set_operating_conditions)
    set_operating_conditions(m)

    runner.step_begin(Steps.initialize)
    init_model(m)

    runner.step_begin(Steps.solve_initial)
    runner.solve_result = solve(m)
    return m

runner.main = main

if __name__ == "__main__":
    runner.run_flowsheet()
```

## What Changed

- Imported `FlowsheetRunner` and `Steps` from `idaes_fi`.
- Added a runner and connected it to `main(runner)`.
- Placed step boundaries around the original build, operating-condition,
  initialization, and solve sequence.
- Assigned the model to `runner.model` during the build step.
- Made `solve(m)` return its existing result and captured it through
  `runner.solve_result`. Solver creation stays inside `solve(m)` with
  the original arguments. No extra solve or solver-setup step was added.
- Replaced the script's direct calls with `runner.run_flowsheet()`.

The step list records the phases. Calls inside `main` preserve the actual
execution order. Existing model construction and operating values remain
unchanged.

This example follows the library's
[API documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md).
It demonstrates wrapping, not a guarantee that the original model solves
successfully.
