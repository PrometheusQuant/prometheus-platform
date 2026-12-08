.DEFAULT_GOAL := help
.PHONY: help setup lint format typecheck arch test check audit mutation docs docs-build dashboard report informe-semanal poster e2e screenshots orquestador mlflow-ui skills

help: ## Muestra esta ayuda
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

setup: ## Crea el entorno e instala los hooks de git
	uv sync
	uv run pre-commit install --hook-type pre-commit --hook-type commit-msg

lint: ## Lint y formato (sin modificar archivos)
	uv run ruff check .
	uv run ruff format --check .

format: ## Corrige formato e imports
	uv run ruff check --fix .
	uv run ruff format .

typecheck: ## Tipado estricto con mypy
	uv run mypy

arch: ## Verifica los límites de la arquitectura hexagonal
	uv run lint-imports

test: ## Tests con cobertura
	uv run pytest

dashboard: ## Abre el dashboard de investigación en http://localhost:8501 (solo lectura)
	uv run streamlit run src/prometheus_platform/api/dashboard/app.py

e2e: ## Pruebas en navegador real contra el dashboard en Docker (Playwright)
	docker compose up -d --build --wait
	uv run --group e2e playwright install chromium
	uv run --group e2e pytest tests/e2e --no-cov --base-url http://127.0.0.1:8501

skills: ## Enlaza la skill oficial de Streamlit (viene con el paquete) en .claude/skills y .agents/skills (PQ-125)
	uv sync --group dashboard
	uv run --group dashboard streamlit skills --yes

poster: ## Póster A3 de la feria con QR, desde los resultados (Typst)
	@command -v quarto >/dev/null || { echo "Falta Quarto: https://quarto.org/docs/get-started/"; exit 1; }
	uv run pq report inputs --out reports/poster
	cd reports/poster && quarto typst compile poster.typ poster.pdf
	cp reports/poster/poster.pdf docs/academico/poster-feria.pdf
	@echo "Póster en docs/academico/poster-feria.pdf"

screenshots: ## Captura cada página del dashboard en reports/storytelling/_img/dashboard/ (--movil: a 375 px)
	docker compose up -d --build --wait
	uv run --group e2e python scripts/capture_dashboard.py

orquestador: ## Interfaz de Dagster en http://127.0.0.1:3000: assets del lakehouse y checks (PQ-22)
	mkdir -p data/.dagster
	DAGSTER_HOME=$(CURDIR)/data/.dagster uv run dagster dev \
		-m prometheus_platform.api.orquestacion.definitions -h 127.0.0.1 -p 3000

mlflow-ui: ## Interfaz de MLflow en http://127.0.0.1:5000, misma versión que uv.lock y sobre una copia de la base (KE-024)
	mkdir -p data/.mlflow-ui
	cp data/mlflow/mlflow.db data/.mlflow-ui/mlflow.db
	MLFLOW_DISABLE_AGENT_HINT=1 uvx --from "mlflow==$$(uv run --no-sync python -c 'import mlflow; print(mlflow.__version__)')" \
		mlflow ui --backend-store-uri sqlite:///$(CURDIR)/data/.mlflow-ui/mlflow.db -h 127.0.0.1 -p 5000

informe-semanal: ## PDF del paper trading de la última semana ISO terminada (PQ-85)
	uv run pq paper weekly-report --pdf

report: ## Genera el informe ejecutivo en PDF desde los resultados (Quarto + Typst)
	@command -v quarto >/dev/null || { echo "Falta Quarto: https://quarto.org/docs/get-started/"; exit 1; }
	uv run pq report inputs --out reports/storytelling
	cd reports/storytelling && quarto render informe.qmd --to typst
	cp reports/storytelling/informe.pdf docs/academico/informe-ejecutivo.pdf
	@echo "Informe en docs/academico/informe-ejecutivo.pdf"

MUTANTES = "prometheus_platform.portfolio_risk.*" "prometheus_platform.research.validation.*" \
	"prometheus_platform.data_platform.gold.x_validate__*" "prometheus_platform.data_platform.gold.x__validate_calendar__*"

MUTATION_UMBRAL = 78  # score ajustado mínimo (%); trinquete: docs/metodologia/mutation-testing.md

mutation: ## Mutation testing del riesgo y la validación con mutmut (~10 min en 8 núcleos; PQ-99)
	rm -rf mutants
	uv run mutmut run $(MUTANTES)
	uv run python scripts/mutmut_informe.py --umbral $(MUTATION_UMBRAL) --salida mutmut-informe.md

audit: ## Busca vulnerabilidades conocidas en las dependencias del uv.lock (pip-audit)
	uv export --frozen --no-emit-project --format requirements-txt -o .audit-requirements.txt
	uvx pip-audit==2.10.1 --requirement .audit-requirements.txt --require-hashes --disable-pip --progress-spinner off
	rm -f .audit-requirements.txt

check: lint typecheck arch test ## Todo lo que corre CI

docs: ## Sirve la documentación en http://127.0.0.1:8000 con recarga en vivo
	uv run mkdocs serve

docs-build: ## Construye el sitio en site/ (falla ante cualquier advertencia)
	uv run mkdocs build --strict
