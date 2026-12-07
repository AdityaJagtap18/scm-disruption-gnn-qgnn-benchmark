from app.adapters import research_experiments_adapter as rea


def test_coverage_matrix_reports_real_complete_30_seed_for_all_12_cells():
    coverage = rea.get_coverage_matrix()
    rows_by_key = {(r["architecture"], r["configuration"]): r for r in coverage["rows"]}
    assert len(rows_by_key) == len(rea.ARCHITECTURES) * len(rea.CONFIGURATIONS)
    for architecture in rea.ARCHITECTURES:
        for configuration in rea.CONFIGURATIONS:
            row = rows_by_key[(architecture, configuration)]
            assert row["status"] == "complete_30_seed", (architecture, configuration, row)
            assert row["seed_count"] == 30
            assert row["missing_seeds"] == []


def test_graphsage_resolves_bare_naming_convention_not_gat_gcn_tagged_dirs():
    # Regression test for the 2026-12-07 bug: GraphSAGE's qgnn_v4 runs have
    # no architecture infix at all, unlike GAT/GCN which embed their tag --
    # a naive glob for "graphsage" found zero runs even though real n=30
    # data existed under the bare naming convention.
    dirs = rea._qgnn_v4_dirs("graphsage", "quantum")
    assert len(dirs) == 30
    for path in dirs.values():
        base = path.split("/")[-1]
        assert "_gat_" not in base
        assert "_gcn_" not in base


def test_qgnn_v4_dirs_excludes_severity_and_diagnostic_scenario_families():
    # Regression test: experiments/qgnn_v4/ also holds an unrelated
    # "severity" scenario and several one-off diagnostic reruns
    # (diag_primary, phase2_primary, primary_phase08_rerun, ...) that must
    # never be counted as part of the primary 30-seed protocol.
    for architecture in rea.ARCHITECTURES:
        for arm in ("matched_classical", "quantum"):
            dirs = rea._qgnn_v4_dirs(architecture, arm)
            for path in dirs.values():
                base = path.split("/")[-1]
                assert "severity" not in base
                assert "diag_" not in base
                assert "phase2" not in base
                assert "phase08_rerun" not in base
                assert "phase3" not in base
                assert "stage2" not in base
                assert "smoke" not in base


def test_qgnn_v4_dirs_deterministically_picks_one_run_per_seed_when_duplicates_exist():
    # Seeds 42-46 have two genuine back-to-back "primary" GAT/GCN reruns on
    # disk (2026-10-29 and 2026-10-30); exactly one run directory must be
    # returned per seed, matching run_significance_tests.py's own
    # chronologically-latest selection.
    dirs = rea._qgnn_v4_dirs("gat", "matched_classical")
    assert len(dirs) == 30
    assert all(isinstance(path, str) for path in dirs.values())
    # Re-running must be stable (no dependence on filesystem iteration order).
    dirs_again = rea._qgnn_v4_dirs("gat", "matched_classical")
    assert dirs == dirs_again


def test_classical_full_dirs_deterministically_picks_latest_rerun_per_seed():
    # experiments/classical_gnn/ has up to 6 genuine reruns for seeds 42-46
    # (hetero_graphsage); must resolve to exactly one directory per seed.
    dirs = rea._classical_full_dirs("graphsage")
    assert len(dirs) == 30
    dirs_again = rea._classical_full_dirs("graphsage")
    assert dirs == dirs_again


def test_multi_seed_summary_gat_quantum_tanh_matches_research_significance_script():
    # The research's own run_significance_tests.py hardcodes this exact
    # N30 comparison (mean=0.892, std=0.063) as its one GAT PR-AUC n=30
    # finding -- this is the discrepancy that was diagnosed and fixed in
    # the adapter's duplicate-seed and severity-family exclusion logic.
    result = rea.get_multi_seed_summary("gat", "quantum_tanh", "pr_auc")
    assert result["n"] == 30
    assert result["mean"] is not None
    assert abs(result["mean"] - 0.892) < 0.001
    assert abs(result["std"] - 0.063) < 0.001


def test_per_seed_values_returns_real_distinct_seeds_not_inferred():
    result = rea.get_per_seed_values("gcn", "classical_full", "pr_auc")
    seeds = [v["seed"] for v in result["values"]]
    assert seeds == sorted(seeds)
    assert len(set(seeds)) == len(seeds)
    assert len(seeds) == 30


def test_experiment_metadata_returns_none_for_nonexistent_seed():
    assert rea.get_experiment_metadata("gat", "classical_full", 999999) is None


def test_significance_table_reads_the_real_csv_without_recomputing():
    result = rea.get_significance_table()
    assert result["rows"]
    row = result["rows"][0]
    assert "holm_adjusted_p_ttest" in row
    assert "comparison" in row
