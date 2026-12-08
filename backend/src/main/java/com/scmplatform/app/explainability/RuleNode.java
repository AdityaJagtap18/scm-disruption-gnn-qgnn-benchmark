package com.scmplatform.app.explainability;

import java.util.List;
import java.util.Map;

/**
 * One node in the hierarchical Rule Explorer tree. A node is either a
 * category/parent grouping (e.g. "Region Generation") or a leaf detailing
 * one specific formula/attribute/check (e.g. "geopolitical_risk"). Content
 * is grounded in two sources: `docs/SCM_GENERATOR_WALKTHROUGH.md` (seed-
 * traced real examples, verified against `data/benchmark/` files) and the
 * real `src/scm_dataset/` source (function/file references, config
 * defaults). `exampleValues` are explicitly seed-specific illustrations,
 * not claims about every dataset. `notes` carries any discrepancy between
 * the walkthrough and the source found during this audit, or a disclosed
 * verification limit -- never silently reconciled.
 */
public record RuleNode(
        String id,
        String parentId,
        String name,
        String category,
        String description,
        String formula,
        Map<String, String> parameters,
        Map<String, String> defaults,
        List<String> dependsOn,
        List<String> exampleValues,
        String sourceFile,
        String sourceFunction,
        boolean configurable,
        String notes
) {}
