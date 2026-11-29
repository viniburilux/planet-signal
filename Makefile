.PHONY: run test docker
run: ## sobe a API + site em http://localhost:8000
	uvicorn backend.app:app --host 0.0.0.0 --port 8000
test: ## roda os testes
	pytest backend/tests -q
docker: ## build + run em Docker (um comando: make docker)
	docker build -t planet-signal . && docker run --rm -p 8000:8000 planet-signal
