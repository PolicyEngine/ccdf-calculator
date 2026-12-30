"""Exercise the nested measure function through main, without a data bundle."""

import sys
from types import SimpleNamespace
from unittest.mock import mock_open, patch

import pytest


class Series:
    """Minimal weighted comparisons, boolean indexing and sums for data-only CI."""

    def __init__(self, values, weights=None):
        self.values = list(values)
        self.weights = weights if weights is not None else [1] * len(self.values)

    def __iter__(self):
        return iter(self.values)

    def __eq__(self, other):
        return Series([v == other for v in self], self.weights)

    def __lt__(self, other):
        return Series([v < other for v in self], self.weights)

    def __gt__(self, other):
        return Series([v > other for v in self], self.weights)

    def __and__(self, other):
        return Series([a and b for a, b in zip(self, other, strict=True)], self.weights)

    def __getitem__(self, mask):
        indices = [i for i, keep in enumerate(mask) if keep]
        return Series(
            [self.values[i] for i in indices], [self.weights[i] for i in indices]
        )

    def sum(self):
        return sum(v * w for v, w in zip(self, self.weights, strict=True))


class Simulation:
    def __init__(self, families):
        states, ages, self.expenses, subsidies, weights = zip(*families)
        self.members = [i for i, group in enumerate(ages) for _ in group]
        self.populations = {"spm_unit": self}
        self.subsidy = Series(subsidies, weights)
        self.people = {
            "state_code_str": Series(states[i] for i in self.members),
            "age": Series(age for group in ages for age in group),
            "person_weight": Series(weights[i] for i in self.members),
            "child_care_subsidies": Series(subsidies[i] for i in self.members),
        }

    def impute(self, year, mode):
        self.people["childcare_hours_per_day"] = Series(
            8 if age < 13 and (mode == "eligible" or self.expenses[i] > 0) else 0
            for age, i in zip(self.people["age"], self.members, strict=True)
        )

    def calculate(self, name, period, map_to=None):
        return self.people[name]

    def calc(self, name, period, map_to=None):
        if name == "child_care_subsidies" and map_to is None:
            return self.subsidy
        return Series(self.people[name], self.people["person_weight"].values)

    def value_from_first_person(self, states):
        return Series(
            states.values[self.members.index(i)] for i in range(len(self.expenses))
        )

    def any(self, mask):
        included = {j for j, keep in zip(self.members, mask, strict=True) if keep}
        return Series(i in included for i in range(len(self.expenses)))


def simulate(*families):
    engine = SimpleNamespace(
        us=SimpleNamespace(managed_microsimulation=lambda: Simulation(families))
    )
    # CI installs only pytest. The aggregation needs just asarray after imputation.
    arrays = SimpleNamespace(asarray=lambda x: x)
    with patch.dict(sys.modules, numpy=arrays, policyengine=engine):
        import microsim

        with (
            patch.object(microsim, "np", arrays),
            patch.object(sys, "argv", ["microsim.py"]),
            patch("importlib.metadata.version", return_value="test"),
            patch.object(microsim, "impute_inputs", Simulation.impute),
            patch.object(microsim, "open", mock_open(), create=True),
            patch.object(microsim.json, "dump") as dump,
        ):
            microsim.main()
            return dump.call_args.args[0]


@pytest.mark.parametrize("region", ["CA", "national"])
def test_paid_care_requires_expenses(region):
    # State, ages, expenses, modeled subsidy, survey weight.
    result = simulate(("CA", [4], 500, 100, 1), ("CA", [6], 0, 50, 1))
    totals = result["national"] if region == "national" else result["states"][region]
    assert totals["eligible_families"] == 2
    assert totals["potential_annual_subsidy"] == 150
    paid = totals["paid_care"]
    assert (paid["eligible_families"], paid["annual_subsidy"]) == (1, 100)


@pytest.mark.parametrize(
    "region, families, dollars", [("CA", 2, 200), ("NY", 3, 120), ("national", 5, 320)]
)
def test_weighted_families_and_mixed_ages(region, families, dollars):
    result = simulate(
        ("CA", [4, 13], 500, 100, 2),
        ("CA", [7], 0, 50, 4),
        ("NY", [6], 300, 40, 3),
        ("NY", [13], 200, 25, 5),
    )
    totals = result["national"] if region == "national" else result["states"][region]
    paid = totals["paid_care"]
    assert paid["eligible_children"] == paid["children_in_paid_care"] == families
    if region != "national":
        assert paid["sample_units"] == 1
    assert (paid["eligible_families"], paid["annual_subsidy"]) == (families, dollars)
    if region == "national":
        assert totals["eligible_families"] == 9
        assert totals["potential_annual_subsidy"] == 520
