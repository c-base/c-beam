c-beam
======

c-beam backend based on django

c-beam API: `/api` on the c-beam host (from crew network only)

## Security Notice

⚠️ **Important**: This application has been updated with security improvements. The `SECRET_KEY` is no longer hardcoded and must be set via environment variables.

## Local Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd c-beam
   git submodule update --init   # the c-base-bootstrap theme under cbeamd/static
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # generate a key and put it into .env as SECRET_KEY=...
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

   `SECRET_KEY` has no default: without it in `.env` (or the environment) every
   `manage.py` command and `pytest` fail on import with
   `UndefinedValueError: SECRET_KEY not found`, so do this before the steps
   below. The other entries in `.env.example` are placeholders too — see
   [Environment Variables](#environment-variables).

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run database migrations**
   ```bash
   cd c-beamd
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Run tests**
   ```bash
   cd ..                         # back to the repository root, where pytest.ini lives
   pytest
   MQTT_ENABLED=False pytest     # away from the c-base network
   pytest c-beamd/cbeamd/test_jsonrpc.py::TestJSONRPCHandler::test_parse_error   # a single test
   ```

   `pytest.ini` supplies the settings module and puts `c-beamd/` on the python
   path, so no `PYTHONPATH` or `DJANGO_SETTINGS_MODULE` has to be set by hand.
   pytest itself comes with `requirements.txt`.

   From the repository root, `make test` does the same with `MQTT_ENABLED=False` already
   set, `make coverage` adds a line and branch coverage report, and
   `make coverage-html` writes a browsable one to `htmlcov/`.

6. **Start development server**
   ```bash
   cd c-beamd
   python manage.py runserver
   ```

## Environment Variables

Copy `.env.example` to `.env` and configure:

- `SECRET_KEY`: Django secret key (generate a new one for production)
- `DEBUG`: Set to `False` in production
- `ALLOWED_HOSTS`: Comma-separated list of allowed hosts
- `DATABASE_*`: Database configuration (use PostgreSQL in production)
- `CSRF_TRUSTED_ORIGINS`: Trusted origins for CSRF protection

## Running with podman-compose

`podman-compose.yml` runs the image with `c-beamd/` bind-mounted over the copy
inside it and the `.env` from the repository root. The make targets wrap it
and work from the repository root; they use `podman-compose` when installed
and fall back to the `docker compose` / `podman compose` plugin (override with
`COMPOSE=...`):

```bash
make build        # (re)build the image — needed after a change to requirements.txt
make up           # start in the background
make logs         # follow gunicorn's output
make restart      # after source edits
make down
```

### starting at boot

the service has `restart: always`, so the container is restarted when it
exits and when the machine boots. the policy is stored with the container
when it is created — an existing one has to be recreated once:

```bash
make down && make up
```

docker's daemon does the rest by itself. podman has no daemon; there the
restart at boot is the job of a systemd unit that ships with podman and has
to be enabled once, for the account that owns the container:

```bash
# rootless (the container belongs to a user, e.g. c-beam)
systemctl --user enable podman-restart.service
sudo loginctl enable-linger "$USER"   # start that user's services at boot, without a login

# rootful
sudo systemctl enable podman-restart.service
```

`make down` removes the container, so after it nothing comes back at boot
until the next `make up`.

`make up` does not run migrations (`c-beamd/start` only collects static
files), so after pulling new migrations:

the collected files are served by the app itself (whitenoise), so the proxy in
front needs no `/static/` location of its own.

```bash
make migrate
make shell                          # manage.py shell
make manage cmd="showmigrations"    # any other manage.py command
```

These run inside the running container, with `/opt/c-beamd` as working
directory, which is where a relative `DATABASE_NAME` such as `c-beam.sqlite`
resolves. While the stack is down, e.g. to migrate before the first `make up`,
add `mode=run` to start a one-off container instead: `make migrate mode=run`.

## Running with Docker

Build from the repository root:

```bash
make image     # or: docker build . -t c-beamd
```

The image ships the application at `/opt/c-beamd` and runs it as it is, so
there are two ways to start it.

**Self-contained** — nothing from the host but the environment. No `.env` and no
`local_settings.py` are baked into the image (see `.dockerignore`), and
`SECRET_KEY` has no default, so the env file has to be passed in:

```bash
make run
# or: docker run --env-file .env --name c-beamd -p 4254:4254 -it c-beamd
```

**Live source** — a bind mount at the same path shadows the copy in the image,
so the working tree runs instead and edits need no rebuild. This is the mode to
develop in, and the one that picks up a local `cbeamd/local_settings.py`:

```bash
make run-dev
# or: docker run -v "$PWD":/opt/c-beamd --name c-beamd -p 4254:4254 -it c-beamd
```

Both serve on <http://localhost:4254>.

The make targets work with either engine: they call whichever of `docker` and
`podman` is on `PATH`, docker first. Force one with `make CONTAINER=podman
run`, or pin it for this machine in an untracked `Makefile.local`
(`CONTAINER := podman`), which can also override `image`, `name` and `port`. On
an SELinux host, rootless podman may need `:z` appended to the bind mount in
`run-dev`.

The database follows `DATABASE_NAME`. Under `run` it defaults into the
container's writable layer and dies with the container; to keep it, point
`DATABASE_NAME` at `/data/c-beam.sqlite` and add `-v c-beamd-data:/data`.
Postgres needs no volume, just the `DATABASE_*` variables.

## Airlock LEDs (c_leuse)

the led stripe in the airlock is driven by `c_leuse_leds.py` from
<https://github.com/c-base/c_leuse>, which subscribes to the mqtt broker and
passes the payload of `c_leuse/led_pattern` (`C_LEUSE_LED_TOPIC`) to the
arduino firmware. the payload is a pattern name: `off`, `rainbow`,
`notbeleuchtung`, `scanning`, `success` or `failure`; the firmware shows
rainbow for anything it does not know. `set_stripe_pattern` accepts those
names as well as the numeric ids of the old cerebrum api (0 off, 1 rainbow,
2 success, 4 failure, 10 notbeleuchtung, others rainbow). speed, offset and
buffer no longer exist on this hardware; the json-rpc methods remain as no-ops.

## Push notifications (FCM)

the android app gets its pushes through firebase cloud messaging (pyfcm). the
service account json is looked up at `FCM_SERVICE_ACCOUNT_FILE`, which defaults
to `<BASE_DIR>/fcm.json` — `/opt/c-beamd/fcm.json` inside the container, where
`podman-compose.yml` mounts it. `FCM_PROJECT_ID` has to match the `project_id`
inside that file. pyfcm only opens the file on the first send, so a wrong path
shows up as "The service account file does not exist or is not a regular file"
when calling e.g. `gcm_send_test`, not at startup.

## Web assistant (c-beam fragen)

the android app's voice assistant, rebuilt for the browser: `/assistant` shows a
terminal where crew can type (or hold the microphone button and speak) a question
or a command, and the station's language model answers or proposes a tool call.
`AI-ASSISTANT.md` describes the original; `ASSISTANT-TODO.md` what was built and
how it deviates. the browser only ever talks to c-beam — django talks to the ai
server and to qdrant on its behalf, so the qdrant key never leaves the server.

the assistant needs the station's ai server (whisper, chat model, embeddings)
and the knowledge base, both reachable from the crew network only:

```
AI_URL=https://ai.example.org/ollama/v1         # empty disables the assistant
AI_MODEL=gemma4:e4b
AI_WHISPER_MODEL=Whisper-Large-v3-Turbo
AI_EMBED_MODEL=nomic-embed-text-v1-GGUF
RAG_URL=http://qdrant.example.org:8123
RAG_KEY=                                        # empty: no knowledge base, no station_knowledge tool
RAG_COLLECTION=cbase_knowledge
KNOWLEDGE_SOURCE=qdrant                         # or sandy: sandy strands over SANDY_URL, slower
```

what the model may do is fixed in `cbeamd/assistant/tools.py`: station queries
(who is on board, bar, events, missions, artefacts, the knowledge base), login
and logout of the logged-in user, and, only after the user confirms in the
terminal, an announcement, a spoken text or a sound over c_out (shout). answers are read aloud in the
browser if the user switches that on; nothing the assistant says goes over the
station's speakers. a chat request can take up to 60 s, so a reverse proxy in
front of c-beam needs a read timeout of at least 90 s for `/assistant/`.

## JSON RPC

- Testing with curl:
  - `curl -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":"id","method":"eta","params":[]}' http://localhost:8000/rpc/`

- Commands: see [methods](#methods) below.

### authenticating as a crew member (android app, own clients)

c-beam accepts oauth2 bearer tokens issued by the c-base identity provider on
both the json-rpc endpoint and the rest api:

    Authorization: Bearer <access token>

log in at the identity provider (`https://c-base.org/oauth/`) with
authorization code + pkce, then send the access token with every request. the
idp currently issues opaque access tokens; c-beam checks those through the
idp's introspection endpoint and takes the crew nickname from the `username`
it reports. jwt access tokens are validated locally against the idp's jwks
instead — that is the form the mqtt broker needs, should the idp switch.
json-rpc methods marked as authenticated answer error `-32000` (http 401) with
the reason in `error.data` when the token is missing or refused; the rest api
answers 401 with a `WWW-Authenticate: Bearer` challenge.

the web ui can log in through the same identity provider: `/login/` shows the
password form for local accounts plus a "mit c-base-account anmelden" button
for crew members.

operators configure this through the `OAUTH_*` entries in `.env.example`.

### methods

all 98 registered methods, grouped by the module under `cbeamd/views/` that
defines them, with the parameters a caller passes (positional as a json array,
or by name as a json object) and the first line of the docstring where there
is one. the registry is the source of truth — `get_jsonrpc_methods()` in
`cbeamd/json_rpc_client.py` returns it once `cbeamd.views` has been imported.
all methods are open on the crew network unless marked *authenticated*.

**activity**

- `activitylog()` — returns the current c-game activitylog
- `logactivity(user, activity, ap)` — log an activity for user with the description activity and ap activity points

**audio**

- `monmessage(message)` — display message on the display in the airlock (c_leuse)
- `tts(voice, text)` — perform text-to-speech over c_out with voice saying text
- `r2d2(text)` — perform text-to-r2d2 over c_out with voice saying text
- `play(file)` — play sound file via c_out
- `setvolume(volume)` — set c_out volume to volume
- `getvolume(volume)` — get the current c_out volume
- `voices()` — get a list of available voices for text-to-speech
- `sounds()` — returns a list of sounds available to play via c_out
- `c_out()` — plays a random sound via c_out
- `announce(text)` — perform a text-to-speech announcement via c_out
- `remind(reminder)` — broken over rpc: the handler is declared `remind(user, reminder)` without a `request` parameter, so the request object lands in `user`

**auth**

- `login(user)` — login in to c-beam
- `force_login(user)` — login in to c-beam ignoring the current online state
- `stealth_login(user)` — log in to c-beam without text-to-speech greeting
- `logout(user)` — log out from c-beam
- `stealth_logout(user)` — log out from c-beam without text-to-speech greeting
- `force_logout(user)` — log out from c-beam ignoring the current status
- `wifi_login(user)` — login to c-beam via wifi
- `tagevent(user)`
- `unknown_tag(rfid)`

**bar**

- `barschnur(pizza, sushi, inder)`
- `trafotron(value)`
- `barstatus(status)` — set the bar status to status
- `get_barstatus()` — get the current bar status
- `get_prices()` — get the bar's price list: rows of `[name, litres, %vol, crew price, alien price, additives]`. the same over rest: `GET /api/v1/prices/`

**display**

- `lte(user, args)`
- `setdigitalmeter(meterid, value)`
- `ddate()` — returns the current ddate
- `fnord()`
- `cerebrumNotify(device_name, event_source_path, new_state)`
- `toggle_burningman()`
- `reddit()`
- `barbutton(pressed)`
- `ampel(red, yellow, green)`
- `ampelblink(program)`
- `issues()`
- `hand_help()`
- `hand_commands()`
- `hand_translate(command)`

**eta**

- `available()`
- `who()` — list all user that have logged in.
- `eta(user, text)` — set eta for user to the time specified in text (HHMM free text)
- `seteta(user, eta)` — set eta for user to the time specified in eta (HHMM)
- `subeta(user)` — subscripe to ETA notifications via XMPP/IRC
- `unsubeta(user)` — unsubscripe to ETA notifications via XMPP/IRC
- `subarrive(user)` — subscribe to boarding notifications via XMPP/IRC
- `unsubarrive(user)` — unsubscribe to boarding notifications via XMPP/IRC
- `newetas()`
- `arrivals()`
- `achievements()`
- `activities()`
- `cleanup()`

**events**

- `events()` — get todays events
- `event_list()` — get todays events with details
- `event_detail(id)` — get details for event with id id

**hardware**

- `smile()` — *authenticated*
- `hwstorage()`
- `artefact_list()` — returns a list of available artefacts, read from the artefact guide: `{name, slug, title, url}` each — `name` is the url name, `slug` is `/artefact/<name>`, `title` the display name
- `artefact_base_url()` — returns the base URL for artefacts
- `app_data()` — returns a large data structure that contains all current status information that is required by the c-beam app

**helpers**

- `log_stats()` — broken over rpc: the handler takes no `request` parameter, so every call answers `-32602`
- `get_stats()` — returns the currents user stats

**missions**

- `add_mission(short_description)` — add a new mission with a short_description
- `missions()` — returns a list of available missions
- `mission_detail(mission_id)` — returns the details for the mission specified with mission_id
- `mission_assign(user, mission_id)` — assign the mission with mission_id to user
- `mission_cancel(user, mission_id)` — cancel the mission with mission_id for user
- `mission_complete(user, mission_id)` — complete the mission with mission_id for user
- `mission_list()` — returns a list of available missions

**preferences**

- `set_wlan_login(user, enabled)`
- `set_stats_enabled(user, is_enabled)` — enable or disable c-game stats
- `set_push_missions(user, is_enabled)` — enable or disable push notifications for completed missions
- `set_push_boarding(user, is_enabled)` — enable or disable push notifications for boarding members
- `set_push_eta(user, is_enabled)` — enable or disable push notifications for ETAs
- `set_stealthmode(user, duration)` — enable stealthmode for user for duration in hours

**push**

- `gcm_register(user, regid)`
- `gcm_update(user, regid)`
- `fcm_update(user, regid)`
- `gcm_send_test(title, text, username)`

**stripe**

- `set_stripe_pattern(pattern_id)` — set the airlock led stripe pattern. takes a pattern name (off, rainbow, notbeleuchtung, scanning, success, failure) or one of the old numeric ids
- `set_stripe_speed(speed)` — no-op: the c_leuse leds have no speed setting
- `set_stripe_offset(offset)` — no-op: the c_leuse leds have no offset setting
- `set_stripe_buffer(buffer)` — no-op: the c_leuse leds cannot take a raw buffer
- `set_stripe_default()` — set the airlock led stripe to the default pattern: rainbow while someone is on board, notbeleuchtung when the station is empty
- `notbeleuchtung()` — set the airlock led stripe pattern to emergency lights
- `rainbow()` — set the airlock led stripe pattern to rainbow

**user**

- `get_user_by_id(id)` — get information about a user using his id
- `get_user_by_name(username)` — get information about a user using his nickname
- `getnickspell(user)`
- `setnickspell(user, nickspell)`
- `setwlanlogin(user, enabled)`
- `getwlanlogin(user)`
- `get_autologout(user)`
- `set_autologout(user, autologout)`

**web**

- `user_list()`
- `stats_list()`
