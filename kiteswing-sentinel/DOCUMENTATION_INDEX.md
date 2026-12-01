---
document_id: DOC-001
title: Documentation Index
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Master Documentation Index

This file is the mandatory entry point for all AI coding agents (VS Code Copilot, Gemini CLI, Claude Code, Antigravity) working on **KiteSwing Sentinel**.

## Document Registry

| Doc ID | Path | Title | Layer | Mandatory | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| DOC-000 | `README.md` | Project README & Quickstart | Root | Yes | approved |
| DOC-001 | `DOCUMENTATION_INDEX.md` | Master Documentation Index | Root | Yes | approved |
| DOC-002 | `00_project_foundation/PROJECT_OVERVIEW.md` | Project Overview | 00 Foundation | Yes | approved |
| DOC-003 | `00_project_foundation/PROJECT_REQUIREMENTS.md` | Project Requirements | 00 Foundation | Yes | approved |
| DOC-004 | `00_project_foundation/SCOPE_AND_OBJECTIVES.md` | Scope and Objectives | 00 Foundation | Yes | approved |
| DOC-005 | `00_project_foundation/STAKEHOLDERS_AND_ROLES.md` | Stakeholders and Roles | 00 Foundation | Yes | approved |
| DOC-006 | `01_domain_knowledge/DOMAIN_OVERVIEW.md` | Domain Overview | 01 Domain | Yes | approved |
| DOC-007 | `01_domain_knowledge/DOMAIN_GLOSSARY.md` | Domain Glossary | 01 Domain | Yes | approved |
| DOC-008 | `01_domain_knowledge/BUSINESS_RULES.md` | Business Rules | 01 Domain | Yes | approved |
| DOC-009 | `01_domain_knowledge/REFERENCE_MATERIALS.md` | Reference Materials | 01 Domain | Yes | approved |
| DOC-010 | `02_functional_design/FEATURE_SPECIFICATIONS.md` | Feature Specifications | 02 Functional | Yes | approved |
| DOC-011 | `02_functional_design/WORKFLOWS_AND_PROCESSES.md` | Workflows and Processes | 02 Functional | Yes | approved |
| DOC-012 | `02_functional_design/USE_CASES.md` | Use Cases | 02 Functional | Yes | approved |
| DOC-013 | `03_technical_design/SYSTEM_ARCHITECTURE.md` | System Architecture | 03 Technical | Yes | approved |
| DOC-014 | `03_technical_design/TECH_STACK.md` | Technology Stack | 03 Technical | Yes | approved |
| DOC-015 | `03_technical_design/DATA_DICTIONARY.md` | Data Dictionary | 03 Technical | Yes | approved |
| DOC-016 | `03_technical_design/DATABASE_DESIGN.md` | Database Design | 03 Technical | Yes | approved |
| DOC-017 | `03_technical_design/INTEGRATION_SPECIFICATION.md` | Integration Specification | 03 Technical | Yes | approved |
| DOC-018 | `04_quality_and_security/NON_FUNCTIONAL_REQUIREMENTS.md` | Non-Functional Requirements | 04 Quality | Yes | approved |
| DOC-019 | `04_quality_and_security/SECURITY_REQUIREMENTS.md` | Security Requirements | 04 Quality | Yes | approved |
| DOC-020 | `04_quality_and_security/TEST_STRATEGY.md` | Test Strategy | 04 Quality | Yes | approved |
| DOC-021 | `04_quality_and_security/ACCEPTANCE_CRITERIA.md` | Acceptance Criteria | 04 Quality | Yes | approved |
| DOC-022 | `04_quality_and_security/ERROR_HANDLING.md` | Error Handling | 04 Quality | Yes | approved |
| DOC-023 | `05_execution_and_delivery/IMPLEMENTATION_PLAN.md` | Implementation Plan | 05 Execution | Yes | approved |
| DOC-024 | `05_execution_and_delivery/TASK_BREAKDOWN.md` | Task Breakdown | 05 Execution | Yes | approved |
| DOC-025 | `05_execution_and_delivery/CODING_STANDARDS.md` | Coding Standards | 05 Execution | Yes | approved |
| DOC-026 | `05_execution_and_delivery/DEPLOYMENT_AND_ENVIRONMENT.md` | Deployment and Environment | 05 Execution | Yes | approved |
| DOC-027 | `06_agent_context/AGENTS.md` | Agent Master Instructions | 06 Agent Context | Yes | approved |
| DOC-028 | `06_agent_context/AGENT_WORKFLOW.md` | Agent Execution Workflow | 06 Agent Context | Yes | approved |
| DOC-029 | `06_agent_context/PROJECT_CONSTRAINTS.md` | Project Constraints | 06 Agent Context | Yes | approved |
| DOC-030 | `06_agent_context/DECISION_LOG.md` | Architecture Decision Log | 06 Agent Context | Yes | approved |
| DOC-031 | `06_agent_context/CHANGELOG.md` | Project Changelog | 06 Agent Context | Yes | approved |
| DOC-032 | `06_agent_context/KNOWN_ISSUES.md` | Known Issues & Limitations | 06 Agent Context | Yes | approved |

## Reading Order for New Agent Sessions
1. `06_agent_context/AGENTS.md` & `06_agent_context/PROJECT_CONSTRAINTS.md`
2. `00_project_foundation/PROJECT_OVERVIEW.md` & `00_project_foundation/SCOPE_AND_OBJECTIVES.md`
3. `01_domain_knowledge/BUSINESS_RULES.md`
4. `03_technical_design/SYSTEM_ARCHITECTURE.md` & `03_technical_design/TECH_STACK.md`
5. `05_execution_and_delivery/TASK_BREAKDOWN.md` (to pick the next pending task `T-*`)
