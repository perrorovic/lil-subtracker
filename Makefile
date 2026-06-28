.PHONY: start stop build reload reload-backend reload-frontend reload-prod start-prod restart

start:
	docker compose up -d

stop:
	docker compose down

build:
	docker compose build

reload:
	docker compose up --build -d

reload-backend:
	docker compose up --build -d lil-subtracker-backend

reload-frontend:
	docker compose up --build -d lil-subtracker-frontend

reload-prod:
	docker compose --env-file .env.production up --build -d

start-prod:
	docker compose --env-file .env.production up -d

restart:
	docker compose restart