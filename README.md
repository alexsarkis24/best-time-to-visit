# Best Time to Visit

![Tests](https://github.com/alexsarkis24/best-time-to-visit/actions/workflows/tests.yml/badge.svg)

Find the best months to visit any city, based on ten years of real daily weather and the kind of trip you want.

**Try it:** <https://best-time-to-visit.onrender.com/> (the free server sleeps when idle, so the first visit can take about a minute)

- **Compare** up to five cities, and see which is best for your dates
- **Explore** 50 popular destinations, ranked for any month
- **Tailor** the results to a city, beach or outdoors trip, and to how much you mind rain
- **Understand** every result: each score comes with a plain explanation and the numbers behind it
- **Share** a comparison by copying the page address

## How it works

Each day from 2016 to 2025 gets a comfort score from 0 to 100, based on its high temperature, rain and sunshine. A month's score is the average of all its days. The "How it works" page in the app explains the details and limits.

Weather for 50 popular destinations is stored in the `data/` folder, so those pages load instantly and keep working when the weather service is busy. Other cities are looked up live with the free [Open-Meteo](https://open-meteo.com/) API, which needs no API key.

| Folder | Contents |
|---|---|
| `app/` | The logic: API client (`open_meteo.py`), scoring (`scoring.py`), and finding places and weather (`destinations.py`) |
| `web_app/` | The Flask app: pages (`routes.py`), trip preferences, text formatting, templates and styles |
| `data/` | Ten years of daily weather for popular destinations |
| `scripts/` | The script that built the `data/` folder |
| `test/` | Automated tests |
| `docs/` | Requirements document |

## Setup

You need Python 3.11 or newer.

Clone the repository and go to its folder:

```sh
git clone https://github.com/alexsarkis24/best-time-to-visit.git
cd best-time-to-visit
```

Create and activate a virtual environment, with Anaconda:

```sh
conda create -n best-time-env python=3.12
conda activate best-time-env
```

Or with Python's built-in `venv`:

```sh
python3 -m venv venv
source venv/bin/activate    # on Windows: venv\Scripts\activate
```

Install the packages:

```sh
pip install -r requirements.txt
```

### Environment variables

Copy the example file to a new file called `.env`, then replace the value with any long random string:

```sh
cp .env.example .env
```

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs the session cookie that carries messages from one page to the next. Optional on your own computer, recommended on a server. |

The `.env` file is ignored by Git, so your value stays private.

## Usage

Start the web app, then open <http://localhost:5000/>:

```sh
flask --app web_app run
```

On a Mac, if port 5000 is already in use, add `--port 5001` and open that address instead.

To add a popular destination, add it to the list in `scripts/build_dataset.py` and run:

```sh
python -m scripts.build_dataset
```

## Testing

```sh
pytest
```

The tests never use the network, so they run in seconds and work offline. GitHub Actions runs them on every pull request and on every push to `main`.

## Deployment

The app runs on [Render](https://render.com/) as a Python web service:

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn "web_app:create_app()" --timeout 90` |
| Environment variable | `SECRET_KEY`: use Render's "Generate" button |

## Credits and license

Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Temperatures, precipitation and sunshine were converted and rounded.

The code is available under the [MIT License](LICENSE.md).
