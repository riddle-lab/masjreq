"""SIMULATED connector adapters for enterprise tools Mashreq already runs."""

from data360.connectors.adapters.catalog import (
    AlationAdapter,
    AtlanAdapter,
    AxonAdapter,
    ClouderaAdapter,
    CollibraAdapter,
    ConfluentKafkaAdapter,
    InformaticaIdqAdapter,
    Oracle26aiAdapter,
    SqoopAdapter,
    UnityCatalogAdapter,
)
from data360.connectors.base import SimulatedAdapter

ALL_ADAPTERS: list[type[SimulatedAdapter]] = [
    AxonAdapter,
    InformaticaIdqAdapter,
    AtlanAdapter,
    CollibraAdapter,
    AlationAdapter,
    ClouderaAdapter,
    UnityCatalogAdapter,
    SqoopAdapter,
    Oracle26aiAdapter,
    ConfluentKafkaAdapter,
]

__all__ = [
    "ALL_ADAPTERS",
    "AlationAdapter",
    "AtlanAdapter",
    "AxonAdapter",
    "ClouderaAdapter",
    "CollibraAdapter",
    "ConfluentKafkaAdapter",
    "InformaticaIdqAdapter",
    "Oracle26aiAdapter",
    "SqoopAdapter",
    "UnityCatalogAdapter",
]
