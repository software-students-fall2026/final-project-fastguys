# 1 in a Million

[![Game engine CI/CD][engine-badge]][engine-ci]
[![Web app CI/CD][web-badge]][web-ci]
[![Lint][lint-badge]][lint-ci]

**[Play on DigitalOcean](http://162.243.51.92/)** · [Leaderboard](http://162.243.51.92/leaderboard)

Enter a nickname and select **Play**. Try to clear all five stages in one run. A loss ends the run. Ties in Rock Paper Scissors and Blackjack let you try the same stage again.

**Coin Flip → Rock Paper Scissors → Dice Roll → Blackjack → Lucky Number**

The public demo uses HTTP. Choose a public nickname of up to 20 characters. Runs under the same name count toward the same score.

## Run locally

Install [Git](https://git-scm.com/downloads) and a current version of [Docker with Compose](https://docs.docker.com/compose/install/). Start Docker Desktop on macOS or Windows, or Docker Engine on Linux. On Windows, use PowerShell and Linux containers.

```sh
git clone https://github.com/software-students-fall2026/final-project-fastguys.git
cd final-project-fastguys
docker compose version
```

### 1. Configure the app

From the repository root, copy [env.example](env.example) to `.env` if you do not already have one.

| Terminal | Command |
| --- | --- |
| macOS or Linux | `cp -n env.example .env` |
| Windows PowerShell | `if (-not (Test-Path .env)) { Copy-Item env.example .env }` |

Use these local values. If your copy has the database name at the end of `MONGO_URI`, move it to `DB_NAME` as shown here. The web app selects its database by name.

```dotenv
WEB_PORT=8000
MONGO_URI=mongodb://mongodb:27017
DB_NAME=one_in_a_million
GAME_ENGINE_URL=http://game-engine:5001
SECRET_KEY=
```

`WEB_PORT` sets the port you open in your browser. Keep the service names `mongodb` and `game-engine` in the URLs so the web container can reach them.

Leave `SECRET_KEY` empty for local play. The web app generates a temporary key, so restarting it invalidates browser sessions. Completed runs stay in MongoDB's `mongo_data` volume. No starter data, Docker Hub token or cloud account is needed for local play.

For a new deployment, run `openssl rand -hex 32` once on the server. Put the resulting 64 hexadecimal characters after `SECRET_KEY=` in the server's private `.env`. Keep that value across deployments. Never commit `.env` or share the production key.

### 2. Start the services

```sh
docker compose config --services
docker compose build
docker compose up -d --wait --wait-timeout 180
docker compose ps
```

Once `mongodb`, `game-engine` and `web-app` are healthy, open [localhost:8000](http://localhost:8000/). If the port is busy, change `WEB_PORT` to `8001` in `.env`, repeat the startup commands and open [localhost:8001](http://localhost:8001/).

### 3. Play a run

Choose **Play** to start a scored run. At Blackjack, select **Hit** to draw a card or **Stand** to finish your hand. In Lucky Number, guess an integer from 1 to 100.

After a run, open [the local leaderboard](http://localhost:8000/leaderboard) on your chosen port. It ranks the top ten players by rounds cleared, then by fewest attempts, then by earliest join date.

## Check the services

Run these commands in the repository root while the containers are running.

```sh
docker compose exec -T mongodb mongosh --quiet --eval "db.adminCommand({ ping: 1 }).ok"
docker compose exec -T game-engine python -c "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:5001/health', timeout=3).read().decode())"
```

MongoDB should print `1`. The game engine should return `{"status":"good"}`. Both ports are internal to Docker. The engine serves `/health`, so a request to its root path can return 404.

Send a practice flip through the web API to check that it can reach the engine. This leaves the leaderboard unchanged.

```sh
docker compose exec -T web-app python -c "import requests; r = requests.post('http://127.0.0.1:5000/api/games/coin_flip', json={'choice':'heads'}, timeout=10); r.raise_for_status(); print(r.json())"
```

The result shows your call, the side that landed and whether you won. Change `heads` to `tails` to make the other call.

## How the services fit together

| Service | Responsibility | Container address |
| --- | --- | --- |
| [Web app](web-app/) | Gunicorn serves the Flask pages and forwards moves to the engine | `web-app:5000` |
| [Game engine](game-engine/) | Coin flips, Blackjack hands and run progression | `game-engine:5001` |
| MongoDB | Stores players, completed runs and leaderboard statistics | `mongodb:27017` |

The engine currently keeps active runs in memory. Restarting the engine clears those runs, even when the MongoDB volume is preserved.

## Tests and builds

To run both test suites outside Docker, install Python 3.12 and [Pipenv](https://pipenv.pypa.io/en/latest/installation.html). Start in the repository root.

```sh
cd game-engine
pipenv sync --dev
pipenv run python -m coverage run --source=. --omit="tests/*" -m pytest tests
pipenv run python -m coverage report -m --fail-under=80
cd ../web-app
pipenv sync --dev
pipenv run python -m pytest --cov=. --cov-fail-under=80
cd ..
```

The [lint workflow][lint-ci] checks both Python folders with Black and Pylint. The project targets at least 80% test coverage per custom service. Each service has its own workflow. Pull requests that change a service run tests and build its image. On a matching push to `main`, the workflow publishes the image to Docker Hub and requests a DigitalOcean deployment using the commit tag.

Nginx forwards public requests to the web app on the Droplet at `127.0.0.1:8000`. MongoDB and the engine stay on the private Docker network.

| Service | GitHub Actions | Docker Hub |
| --- | --- | --- |
| Game engine | [Engine workflow][engine-ci] | [mldanon/fastguys-game-engine](https://hub.docker.com/r/mldanon/fastguys-game-engine) |
| Web app | [Web workflow][web-ci] | [mldanon/fastguys-web-app](https://hub.docker.com/r/mldanon/fastguys-web-app) |

## Logs and shutdown

If a service fails to start, inspect its logs. For example, use `docker compose logs --tail=50 game-engine`. Replace `game-engine` with the service name from `docker compose ps -a`.

Remove the Compose containers and network while keeping the database volume.

```sh
docker compose down
```

## FastGuys

| Teammate | Focus |
| --- | --- |
| [Danial Sagimbayev](https://github.com/catw1thtea) | Chance games and odds |
| [Pranay Engineer](https://github.com/PranayEng) | Blackjack, run tracking and the game engine API |
| [James Li](https://github.com/DyingRavioli) | Game pages and browser flows |
| [Jay Yu](https://github.com/Jayyu2005) | Database, leaderboard and web integration |
| [Daniyal Malik](https://github.com/DaniyalMlk) | Docker Compose, deployment, linting and documentation |

[Project requirements](instructions.md) · [License](LICENSE)

[engine-badge]: https://github.com/software-students-fall2026/final-project-fastguys/actions/workflows/game-engine.yml/badge.svg?branch=main
[engine-ci]: https://github.com/software-students-fall2026/final-project-fastguys/actions/workflows/game-engine.yml
[web-badge]: https://github.com/software-students-fall2026/final-project-fastguys/actions/workflows/web-app.yml/badge.svg?branch=main
[web-ci]: https://github.com/software-students-fall2026/final-project-fastguys/actions/workflows/web-app.yml
[lint-badge]: https://github.com/software-students-fall2026/final-project-fastguys/actions/workflows/lint.yml/badge.svg?branch=main
[lint-ci]: https://github.com/software-students-fall2026/final-project-fastguys/actions/workflows/lint.yml
