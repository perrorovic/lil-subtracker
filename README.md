## What is this

As the name suggest it is lil subscription tracker, which I actually need one, since the normal finance apps that I uses is limited in this regard (ezBookkeeping)

Live demo of this project can be seen on below: *(May be inactive one day when I disable it)*

- https://demo-lil-subtracker.phitc.cc (Live demo)
- https://api-lil-subtracker.phitc.cc (API Documentation)

Below are list of what being used and the requirement to run this project

- Runtime: Docker Compose
- Backend: Python w/ FastAPI, SQLite
- Frontend: SvelteKit + Tailwind

## AI Usage

This is being build with the help of AI, doing the heavy-lifting on the frontend since I dont want to deal with bullshit

## Suggestion

Since the scope is so limited sqlite is just the best for this use-case, if needed for integration you can just simply move to databases of your choices

There is currently no hot-reloading option implemented

To be honest, no one will go into the website to check for ending subscription, therefore I build a notification alert that push to WhatsApp, but this is personal-feature and thus not pushed into this repo

## Installation

- Clone the repository
- Copy `.env.example` to `.env` and adjust if needed (defaults to ports 3001/3002 and `VITE_API_BASE=http://localhost:3001/api`)
- Start it with `make reload` or with `docker compose up --build -d`

Then access (default ports):
- Frontend: `http://localhost:3002`
- Backend API docs: `http://localhost:3001/docs`

For production deployment, copy `.env.example` to `.env.production`, set `VITE_API_BASE` to the public backend URL, then `make reload-prod`.

## Known Issues

Since I run this on my main server which is also my DNS/DHCP resolver, I will get these timeout error as it point to itself on `etc/resolv.conf` but this will run like normal when it retrying with the later options (This will not happen on your machine)

![Timeout error](media/ShZTI2w.png)

## Preview

| Screenshot | Preview |
|---|---|
| ![Dashboard](media/UtTLnzk.png) | ![Add subscription modal](media/OT8HBHP.png) |
| ![Mobile view](media/AqTsu3O.png) | ![API docs](media/7ikm1jT.png) |
