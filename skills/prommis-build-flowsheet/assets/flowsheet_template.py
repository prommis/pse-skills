"""Starting template for an Inspector-connected IDAES/PrOMMiS/WaterTAP model."""

from pyomo.environ import ConcreteModel
from idaes.core import FlowsheetBlock
from idaes_fi import FlowsheetRunner, Steps


runner = FlowsheetRunner(steps=[Steps.build])


def build_model():
    """Construct the requested process model."""
    model = ConcreteModel()
    model.fs = FlowsheetBlock(dynamic=False)
    add_property_packages(model)
    add_units(model)
    connect_units(model)
    return model


def add_property_packages(model):
    """Add the material property packages needed by the requested units."""


def add_units(model):
    """Add the requested equipment using compatible property packages."""


def connect_units(model):
    """Add stream connections and expand the network after declaring all arcs."""


def main(runner):
    runner.step_begin(Steps.build)
    runner.model = model = build_model()
    return model


runner.main = main

if __name__ == "__main__":
    model = runner.run_flowsheet()
