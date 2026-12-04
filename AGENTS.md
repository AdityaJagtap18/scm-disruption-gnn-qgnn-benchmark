# Local Agent Context & Workflow Rules

You are operating with a 24,576-token local context window. Be token-frugal and methodical:

1. **Single-agent execution**: Work directly with `read`, `edit`, `write`, `glob`, `grep`, and `bash`. Never spawn subagents.
2. **Scoped search only**: Restrict `glob`, `grep`, and `find` to active code directories: `src/`, `backend/src/`, `frontend/src/`, `python-runtime/`, `tests/`, `scripts/`, `configs/`, `infra/`.
3. **Never scan heavy directories**: Do not run `find` or `ls -R` on repo root, `experiments/`, `.venv/`, `data/`, `frontend/node_modules/`, `backend/target/`, `MSE_Phase1/`, `report_build/`, or `report_assets/`.
4. **Targeted reads**: Always inspect files with `offset` and `limit` (under 150 lines per read) after locating symbols with `grep`.
5. **Verify & review**: Run relevant checks (`pytest`, `mvn test`, `ng build`) and inspect `git diff` before concluding edits.
