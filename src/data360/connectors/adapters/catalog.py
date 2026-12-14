"""Concrete SIMULATED adapters — native-shaped payloads for each enterprise tool."""

from __future__ import annotations

from typing import Any, ClassVar

from data360.connectors.base import SimulatedAdapter
from data360.connectors.fixtures import (
    BANK_EXISTING_INVENTORY,
    DATA360_DATA_PRODUCTS,
    DATA360_KNOWLEDGE_PRODUCTS,
    DATA360_LINEAGE_EDGES,
)
from data360.domain.connectors import ConnectorCapability, SyncDiffItem


class AxonAdapter(SimulatedAdapter):
    id = "axon"
    name = "Informatica Axon"
    category = "governance"
    vendor = "Informatica"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.PUSH_GLOSSARY.value,
        ConnectorCapability.EXPORT_DP_KP.value,
    ]
    description = (
        "SIMULATED Axon glossary / data-governance sync — absorb existing Axon terms "
        "and push Data360 KP business terms as Axon glossary entries."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "axon_url": "https://axon.mashreq.local",
        "workspace": "Treasury Governance",
        "auth_mode": "service_account",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        glossary_terms = []
        for kp in DATA360_KNOWLEDGE_PRODUCTS:
            for term in kp["terms"]:
                glossary_terms.append(
                    {
                        "objectType": "GlossaryTerm",
                        "axonId": f"AXON-{kp['id']}-{term.replace(' ', '_').upper()}",
                        "name": term,
                        "parentGlossary": "Data360 Treasury",
                        "description": f"Synced from Knowledge Product {kp['id']}",
                        "status": "ACTIVE",
                        "sourceSystem": "Data360",
                        "kp_ref": kp["id"],
                    }
                )
        native = {
            "format": "informatica_axon_glossary_v1",
            "simulated": True,
            "workspace": self._config["workspace"],
            "glossaryTerms": glossary_terms[:8],
            "systemsOnboarded": BANK_EXISTING_INVENTORY["axon"],
        }
        diffs = self._import_existing("GlossaryTerm") + self._kp_diffs("GlossaryTerm", "AXON-")
        return native, diffs


class InformaticaIdqAdapter(SimulatedAdapter):
    id = "informatica-idq"
    name = "Informatica IDQ"
    category = "quality"
    vendor = "Informatica"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.RUN_DQ.value,
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.EXPORT_DP_KP.value,
    ]
    description = (
        "SIMULATED Informatica IDQ — map Data360 DQ expectations to IDQ rule specs "
        "and scorecards for treasury tables."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "idq_url": "https://idq.mashreq.local",
        "project": "Treasury_DQ",
        "scorecard": "Treasury_Gold_Scorecard",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        rules = [
            {
                "ruleSpec": {
                    "name": "no_duplicate_trade_booking",
                    "ruleType": "Uniqueness",
                    "expression": "COUNT(DISTINCT trade_id) = COUNT(*)",
                    "dataset": "DP-TRADE-POSITIONS",
                    "threshold": 0,
                    "severity": "critical",
                }
            },
            {
                "ruleSpec": {
                    "name": "limit_amount_positive",
                    "ruleType": "Range",
                    "expression": "limit_amount > 0",
                    "dataset": "DP-LIMIT-MASTER",
                    "threshold": 0,
                    "severity": "critical",
                }
            },
            {
                "ruleSpec": {
                    "name": "counterparty_id_resolved",
                    "ruleType": "Referential",
                    "expression": "golden_cpty_id IS NOT NULL",
                    "dataset": "DP-TRADE-POSITIONS",
                    "threshold": 0.01,
                    "severity": "major",
                }
            },
        ]
        scorecard = {
            "name": self._config["scorecard"],
            "overallScore": 0.94,
            "dimensions": {
                "completeness": 0.97,
                "uniqueness": 0.91,
                "validity": 0.95,
                "consistency": 0.93,
            },
            "asOf": "2026-12-14",
        }
        native = {
            "format": "informatica_idq_rules_v1",
            "simulated": True,
            "project": self._config["project"],
            "ruleSpecs": rules,
            "scorecard": scorecard,
            "existingRules": BANK_EXISTING_INVENTORY["informatica-idq"],
        }
        diffs = self._import_existing("RuleSpec") + [
            SyncDiffItem(
                entity_type="RuleSpec",
                native_id=r["ruleSpec"]["name"],
                data360_id=r["ruleSpec"]["dataset"],
                action="pushed",
                summary=f"Push DQ rule {r['ruleSpec']['name']}",
            )
            for r in rules
        ] + [
            SyncDiffItem(
                entity_type="Scorecard",
                native_id=scorecard["name"],
                data360_id="DP-TRADE-POSITIONS",
                action="updated",
                summary=f"Refresh scorecard overall={scorecard['overallScore']}",
            )
        ]
        return native, diffs


class AtlanAdapter(SimulatedAdapter):
    id = "atlan"
    name = "Atlan"
    category = "catalog"
    vendor = "Atlan"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.SYNC_LINEAGE.value,
        ConnectorCapability.PUSH_GLOSSARY.value,
        ConnectorCapability.EXPORT_DP_KP.value,
    ]
    description = (
        "SIMULATED Atlan catalog sync — entities, glossary, and lineage edges for "
        "Data360 gold products."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "atlan_url": "https://mashreq.atlan.com",
        "api_key_ref": "vault:atlan-demo",
        "connection_name": "data360-lake",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        entities = []
        for dp in DATA360_DATA_PRODUCTS:
            entities.append(
                {
                    "typeName": "DataSet",
                    "attributes": {
                        "name": dp["id"].lower().replace("-", "_"),
                        "qualifiedName": f"atlan://data360/{dp['id']}",
                        "description": dp["name"],
                        "certificateStatus": "VERIFIED"
                        if dp["certification"] == "certified"
                        else "DRAFT",
                        "ownerUsers": ["data360"],
                        "meanings": [],
                    },
                    "data360_id": dp["id"],
                }
            )
        lineage = [
            {
                "typeName": "Process",
                "attributes": {
                    "name": edge["job"],
                    "qualifiedName": f"atlan://process/{edge['job']}",
                    "inputs": [
                        {
                            "typeName": "DataSet",
                            "uniqueAttributes": {"qualifiedName": edge["from_id"]},
                        }
                    ],
                    "outputs": [
                        {
                            "typeName": "DataSet",
                            "uniqueAttributes": {"qualifiedName": edge["to_id"]},
                        }
                    ],
                },
            }
            for edge in DATA360_LINEAGE_EDGES
        ]
        native = {
            "format": "atlan_entities_v1",
            "simulated": True,
            "entities": entities,
            "lineageProcesses": lineage,
            "glossary": [
                {"name": t, "anchor": kp["id"]}
                for kp in DATA360_KNOWLEDGE_PRODUCTS
                for t in kp["terms"]
            ][:10],
        }
        diffs = (
            self._import_existing("DataSet")
            + self._dp_diffs("DataSet", "atlan://data360/")
            + self._lineage_diffs("Process")
        )
        return native, diffs


class CollibraAdapter(SimulatedAdapter):
    id = "collibra"
    name = "Collibra"
    category = "governance"
    vendor = "Collibra"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.EXPORT_DP_KP.value,
        ConnectorCapability.PUSH_GLOSSARY.value,
        ConnectorCapability.SYNC_LINEAGE.value,
    ]
    description = (
        "SIMULATED Collibra — map Data360 DPs/KPs to Collibra asset types "
        "(Business Term, Data Product, Column) with relations."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "collibra_url": "https://mashreq.collibra.com",
        "community": "Treasury",
        "domain": "Data360 Products",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        assets = []
        for dp in DATA360_DATA_PRODUCTS:
            assets.append(
                {
                    "id": f"COL-{dp['id']}",
                    "name": dp["name"],
                    "displayName": dp["name"],
                    "assetType": {"name": "Data Product"},
                    "status": "Accepted" if dp["certification"] == "certified" else "Candidate",
                    "attributes": {
                        "Data360 ID": dp["id"],
                        "Domain": dp["domain"],
                        "Layer": dp["layer"],
                    },
                }
            )
        for kp in DATA360_KNOWLEDGE_PRODUCTS:
            for term in kp["terms"]:
                assets.append(
                    {
                        "id": f"COL-TERM-{kp['id']}-{term[:12].replace(' ', '')}",
                        "name": term,
                        "assetType": {"name": "Business Term"},
                        "status": "Accepted",
                        "attributes": {"Knowledge Product": kp["id"]},
                    }
                )
        relations = [
            {
                "type": "is grouped by",
                "source": (
                    f"COL-{edge['to_id']}"
                    if str(edge["to_id"]).startswith("DP-")
                    else edge["to_id"]
                ),
                "target": edge["from_id"],
            }
            for edge in DATA360_LINEAGE_EDGES
            if str(edge["to_id"]).startswith("DP-")
        ]
        native = {
            "format": "collibra_assets_v1",
            "simulated": True,
            "community": self._config["community"],
            "assets": assets[:12],
            "relations": relations,
        }
        diffs = [
            *self._import_existing("Asset"),
            *self._dp_diffs("Data Product", "COL-"),
            *self._kp_diffs("Business Term", "COL-TERM-"),
        ]
        return native, diffs


class AlationAdapter(SimulatedAdapter):
    id = "alation"
    name = "Alation"
    category = "catalog"
    vendor = "Alation"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.SYNC_LINEAGE.value,
        ConnectorCapability.PUSH_GLOSSARY.value,
    ]
    description = (
        "SIMULATED Alation catalog / glossary / lineage sync for treasury objects."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "alation_url": "https://alation.mashreq.local",
        "data_source_id": 42,
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        tables = [
            {
                "key": f"alation://ds/{self._config['data_source_id']}/{dp['id'].lower()}",
                "title": dp["name"],
                "description": f"Data360 gold product {dp['id']}",
                "custom_fields": {"dp_id": dp["id"], "certification": dp["certification"]},
            }
            for dp in DATA360_DATA_PRODUCTS
        ]
        native = {
            "format": "alation_catalog_v1",
            "simulated": True,
            "tables": tables,
            "articles": [
                {"title": kp["name"], "body_ref": kp["id"], "glossary_terms": kp["terms"]}
                for kp in DATA360_KNOWLEDGE_PRODUCTS
            ],
            "lineage": DATA360_LINEAGE_EDGES,
        }
        diffs = (
            self._import_existing("table")
            + self._dp_diffs("table", "alation://")
            + self._lineage_diffs("lineage_edge")
        )
        return native, diffs


class ClouderaAdapter(SimulatedAdapter):
    id = "cloudera"
    name = "Cloudera Data Platform"
    category = "platform"
    vendor = "Cloudera"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.SYNC_LINEAGE.value,
    ]
    description = (
        "SIMULATED CDP inventory — Hive/Impala/HDFS/Ozone/NiFi/Ranger metadata absorbed "
        "into Data360 so on-prem lakehouse becomes AI-ready."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "cm_url": "https://cm.cdp.mashreq.local",
        "hive_metastore": "thrift://hms.cdp.mashreq.local:9083",
        "ranger_url": "https://ranger.cdp.mashreq.local",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        native = {
            "format": "cloudera_cdp_inventory_v1",
            "simulated": True,
            "hive": {
                "databases": ["treasury_raw", "treasury_curated", "risk_raw"],
                "tables": [
                    {"db": "treasury_raw", "table": "flexcube_limits", "format": "parquet"},
                    {"db": "treasury_curated", "table": "positions_silver", "format": "orc"},
                ],
            },
            "impala": {"views": ["v_limit_utilization", "v_fx_mtm"]},
            "hdfs": {"paths": ["/treasury/bronze", "/treasury/silver"]},
            "ozone": {"buckets": ["ozone://treasury/raw"]},
            "nifi": {"flows": ["fx_ingest", "limits_cdc_to_bronze"]},
            "ranger": {
                "policies": [
                    {"name": "treasury_ro", "resource": "treasury_*", "access": ["select"]},
                    {
                        "name": "restricted_deny_export",
                        "resource": "restricted_*",
                        "access": ["deny"],
                    },
                ]
            },
            "existing": BANK_EXISTING_INVENTORY["cloudera"],
        }
        diffs = [
            *self._import_existing("cdp_asset"),
            SyncDiffItem(
                entity_type="hive_table",
                native_id="treasury_raw.flexcube_limits",
                data360_id="DP-LIMIT-MASTER",
                action="imported",
                summary="Map Hive table to bronze source for DP-LIMIT-MASTER",
            ),
            SyncDiffItem(
                entity_type="ranger_policy",
                native_id="restricted_deny_export",
                data360_id=None,
                action="imported",
                summary="Import Ranger deny-export as residency guard signal",
            ),
        ]
        return native, diffs


class UnityCatalogAdapter(SimulatedAdapter):
    id = "unity-catalog"
    name = "Databricks Unity Catalog"
    category = "catalog"
    vendor = "Databricks"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.EXPORT_DP_KP.value,
        ConnectorCapability.SYNC_LINEAGE.value,
    ]
    description = (
        "SIMULATED Unity Catalog — catalogs/schemas/tables/lineage + AI Gateway "
        "registration for Data360 products."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "workspace_url": "https://adb-mashreq.azuredatabricks.net",
        "catalog": "main",
        "schema": "treasury",
        "ai_gateway": True,
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        tables = []
        for dp in DATA360_DATA_PRODUCTS:
            tables.append(
                {
                    "full_name": (
                        f"{self._config['catalog']}.{self._config['schema']}."
                        f"{dp['id'].lower().replace('-', '_')}"
                    ),
                    "table_type": "MANAGED",
                    "data_source_format": "DELTA",
                    "columns": [{"name": a, "type_text": "STRING"} for a in dp["attributes"]],
                    "properties": {"data360.dp_id": dp["id"], "data360.layer": dp["layer"]},
                }
            )
        lineage = {
            "table_lineage": [
                {
                    "source_table": edge["from_id"],
                    "target_table": edge["to_id"],
                    "entity_type": "TABLE",
                }
                for edge in DATA360_LINEAGE_EDGES
            ]
        }
        native = {
            "format": "databricks_unity_catalog_v1",
            "simulated": True,
            "catalogs": [{"name": self._config["catalog"]}],
            "schemas": [{"name": f"{self._config['catalog']}.{self._config['schema']}"}],
            "tables": tables,
            "lineage": lineage,
            "ai_gateway": {
                "enabled": self._config["ai_gateway"],
                "registered_endpoints": ["oracle-mcp-restricted", "data360-agents"],
                "note": "AI Gateway registers Oracle MCP for restricted plane (SIMULATED)",
            },
        }
        diffs = (
            self._import_existing("table")
            + self._dp_diffs("table", f"{self._config['catalog']}.{self._config['schema']}.")
            + self._lineage_diffs("table_lineage")
        )
        return native, diffs


class SqoopAdapter(SimulatedAdapter):
    id = "sqoop"
    name = "Sqoop"
    category = "ingestion"
    vendor = "Apache"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
    ]
    description = (
        "SIMULATED Sqoop / containerized ingestion jobs — import jobs and run status "
        "for Flexcube / GL batch extracts into bronze."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "jdbc_url": "jdbc:oracle:thin:@//flexcube-db:1521/ELCM",
        "target_fs": "file:///data/lake/bronze",
        "container_image": "data360/sqoop-runner:demo",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        jobs = [
            {
                "job_id": "sqoop.flexcube_limits",
                "source": "FLEXCUBE.ELCM_LIMITS",
                "target": "bronze/flexcube_limits",
                "status": "SUCCEEDED",
                "rows": 12840,
                "last_run": "2026-12-14T02:15:00Z",
            },
            {
                "job_id": "sqoop.gl_entries",
                "source": "FLEXCUBE.GL_ENTRIES",
                "target": "bronze/gl_entries",
                "status": "SUCCEEDED",
                "rows": 90211,
                "last_run": "2026-12-14T02:40:00Z",
            },
            {
                "job_id": "sqoop.fmc_eod_mtm",
                "source": "FMC.EOD_MTM",
                "target": "bronze/fmc_eod_mtm",
                "status": "RUNNING",
                "rows": 0,
                "last_run": "2026-12-14T03:05:00Z",
            },
        ]
        native = {
            "format": "sqoop_jobs_v1",
            "simulated": True,
            "containerized": True,
            "image": self._config["container_image"],
            "jobs": jobs,
        }
        diffs = self._import_existing("job") + [
            SyncDiffItem(
                entity_type="import_job",
                native_id=j["job_id"],
                data360_id="bronze",
                action="updated" if j["status"] == "SUCCEEDED" else "unchanged",
                summary=f"Job {j['job_id']} status={j['status']} rows={j['rows']}",
            )
            for j in jobs
        ]
        return native, diffs


class Oracle26aiAdapter(SimulatedAdapter):
    id = "oracle-26ai"
    name = "Oracle AI Database 26ai"
    category = "restricted_plane"
    vendor = "Oracle"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.SYNC_LINEAGE.value,
    ]
    description = (
        "SIMULATED Oracle AI Database 26ai restricted-data plane — VPD/redaction, "
        "AI Vector Search, ORDS MCP endpoint for data that cannot leave the bank."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "host": "oracle26ai.mashreq.dc.local",
        "service": "RESTRICTED_TREASURY",
        "vpd_enabled": True,
        "ords_mcp": "https://ords.mashreq.dc.local/mcp",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        native = {
            "format": "oracle_26ai_restricted_v1",
            "simulated": True,
            "schemas": ["RESTRICTED_TREASURY", "AI_VECTOR_POLICY"],
            "features": {
                "ai_vector_search": True,
                "select_ai": True,
                "rdf_property_graph": True,
                "private_agent_factory": True,
                "vpd_redaction": True,
                "ords_mcp_endpoint": self._config["ords_mcp"],
            },
            "tables": [
                {"name": "RESTRICTED_COUNTERPARTY", "vpd": True, "redaction": ["rating_internal"]},
                {"name": "RESTRICTED_LIMIT_EXCEPTION", "vpd": True, "redaction": []},
            ],
            "note": "Restricted plane stays on-prem; cloud agents call via MCP gateway only.",
        }
        diffs = [
            *self._import_existing("schema"),
            SyncDiffItem(
                entity_type="restricted_table",
                native_id="RESTRICTED_COUNTERPARTY",
                data360_id="DP-CUSTOMER-PROFILE",
                action="imported",
                summary="Link restricted counterparty store (VPD) to DP-CUSTOMER-PROFILE",
            ),
        ]
        return native, diffs


class ConfluentKafkaAdapter(SimulatedAdapter):
    id = "confluent-kafka"
    name = "Confluent / Kafka CDC"
    category = "streaming"
    vendor = "Confluent"
    capabilities: ClassVar[list[str]] = [
        ConnectorCapability.IMPORT_METADATA.value,
        ConnectorCapability.SYNC_LINEAGE.value,
    ]
    description = (
        "SIMULATED Confluent Kafka CDC — Debezium topics for Flexcube/FMC feeding "
        "bronze continuously alongside batch Sqoop."
    )
    default_config: ClassVar[dict[str, Any]] = {
        "bootstrap_servers": "pkc-mashreq.confluent.cloud:9092",
        "schema_registry": "https://psrc-mashreq.confluent.cloud",
        "simulated": True,
    }

    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        topics = [
            {
                "name": "cdc.flexcube.limits",
                "partitions": 6,
                "lag": 12,
                "connector": "debezium.flexcube",
                "maps_to": "bronze/flexcube_limits",
            },
            {
                "name": "cdc.fmc.trades",
                "partitions": 12,
                "lag": 3,
                "connector": "debezium.fmc",
                "maps_to": "bronze/fmc_trades",
            },
        ]
        native = {
            "format": "confluent_cdc_v1",
            "simulated": True,
            "topics": topics,
            "connectors": BANK_EXISTING_INVENTORY["confluent-kafka"],
            "lineage_hint": "CDC topic → bronze → silver → gold DP",
        }
        diffs = self._import_existing("topic") + [
            SyncDiffItem(
                entity_type="cdc_topic",
                native_id=t["name"],
                data360_id=t["maps_to"],
                action="updated",
                summary=f"CDC lag={t['lag']} → {t['maps_to']}",
            )
            for t in topics
        ]
        return native, diffs
