# 1 in a Million

[![Game engine CI/CD][engine-badge]][engine-ci]
[![Web app CI/CD][web-badge]][web-ci]
[![Lint][lint-badge]][lint-ci]

**How far can you get on a single run?** Call a coin flip, then try to win five more games in a row. One loss ends the run. A tie in Blackjack deals another hand.

The [run tracker](game-engine/runs.py) defines six stages. The web interface is still in development.

**Coin Flip → Rock Paper Scissors → Dice Roll → Blackjack → Roulette → Lucky Number**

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
```

The web app uses `MONGO_URI` and `DB_NAME` for MongoDB. The three-service configuration uses `WEB_PORT` for the browser and `GAME_ENGINE_URL` for the engine inside Docker.

Keep `.env` out of Git. The local setup needs no Docker Hub token, cloud credentials or starter data. MongoDB starts empty and keeps its files in the `mongo_data` volume.

### 2. Start the services

```sh
docker compose config --services
docker compose up --build --wait
docker compose ps
```

Check the service names in the first command's output.

- **`mongodb` and `game-engine` only** — This is the current setup on `main`. Both services should become healthy. To open the web preview, follow the next section.
- **All three services, including `web-app`** — Once the web Dockerfile is in place, open [localhost:8000](http://localhost:8000) when all three are healthy. If you changed `WEB_PORT`, use that port instead.

### 3. Preview the web app on the two-service setup

While the [web app Dockerfile](web-app/Dockerfile) is empty, you can preview the Flask pages using the Python image built for the game engine. Leave both services running. Run the following command from the repository root in a macOS or Linux shell or Windows PowerShell. It mounts the web source read-only and installs the extra dependencies in a temporary container.

```sh
docker compose run --rm --no-deps --env-from-file .env -p 127.0.0.1:8000:5000 -v "${PWD}/web-app:/web-app:ro" -w /web-app game-engine sh -c "python -m pip install pymongo requests && python app.py"
```

Open [localhost:8000](http://localhost:8000). The current [home page](web-app/templates/index.html) displays `test`. This confirms Flask is serving the template. Press **Ctrl+C** to stop the preview. If port 8000 is busy, change `8000` in the command and browser URL to `8001`.

## Check the services

Run these commands in the repository root while the containers are running.

```sh
docker compose exec -T mongodb mongosh --quiet --eval "db.adminCommand({ ping: 1 }).ok"
docker compose exec -T game-engine python -c "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:5001/health', timeout=3).read().decode())"
```

MongoDB should print `1`. The game engine should return `{"status":"good"}`. Both ports are internal to Docker. The engine serves `/health`, so a request to its root path can return 404.

Try a coin flip directly in the running engine.

```sh
docker compose exec -T game-engine python -c "from games import coin_flip; print(coin_flip('heads'))"
```

The result shows your call, the side that landed and whether you won. Change `heads` to `tails` to make the other call.

## How the services fit together

| Service | Responsibility | Container address |
| --- | --- | --- |
| [Web app](web-app/) | Flask pages for players and the leaderboard | `web-app:5000` in the three-service setup |
| [Game engine](game-engine/) | Coin flips, Blackjack hands and run progression | `game-engine:5001` |
| MongoDB | Planned storage for player records and completed runs | `mongodb:27017` |

The engine currently keeps active runs in memory. Restarting the engine clears those runs, even when the MongoDB volume is preserved.

## Tests and builds

To run the engine tests outside Docker, install Python 3.12 and [Pipenv](https://pipenv.pypa.io/en/latest/installation.html). Start in the repository root.

```sh
cd game-engine
pipenv sync --dev
pipenv run python -m coverage run --source=. --omit="tests/*" -m pytest tests
pipenv run python -m coverage report -m --fail-under=80
cd ..
```

The [lint workflow][lint-ci] checks both Python folders with Black and Pylint. The project targets at least 80% test coverage per custom service. The web test suite and both publishing workflows are still in development. Build locally until a tagged image is available.

| Service | GitHub Actions | Docker Hub |
| --- | --- | --- |
| Game engine | [Engine workflow][engine-ci] | [mldanon/fastguys-game-engine](https://hub.docker.com/r/mldanon/fastguys-game-engine) |
| Web app | [Web workflow][web-ci] | [mldanon/fastguys-web-app](https://hub.docker.com/r/mldanon/fastguys-web-app) |

## Logs and shutdown

If a service fails to start, inspect its logs. For example, use `docker compose logs --tail=50 game-engine`. Replace `game-engine` with the service name from `docker compose ps -a`.

Stop the temporary web preview first if you started one. Then remove the Compose containers and network while keeping the database volume.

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
