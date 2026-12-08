package com.scmplatform.app.explainability;

import java.util.List;
import java.util.Map;

/**
 * One real generation or simulation rule, as implemented in
 * `src/scm_dataset/`. Every field here is transcribed from actual source
 * code (docstrings, function signatures, dataclass defaults) found
 * during a real code audit -- see `GenerationRuleCatalog.java` for the
 * full inventory and `docs/platform-implementation/DATA_ENGINEER_EXPLAINABILITY.md`
 * for the audit trail. This is a STATIC, code-derived catalog: it
 * documents what a rule does and how it's configured, not a per-run
 * execution log (no such instrumentation exists -- see that doc's
 * "What this is NOT" section).
 */
public record GenerationRule(
        String id,
        String name,
        String category,
        String description,
        String sourceFile,
        String sourceFunction,
        List<String> produces,
        Map<String, String> parameters,
        Map<String, String> defaults,
        List<String> dependsOn
) {}
