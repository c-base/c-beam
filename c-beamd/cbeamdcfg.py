"""
static configuration for the c-beam daemon.

secrets belong in the environment (or .env), not in this file — it is tracked in
git. the same goes for everything that names a machine: hostnames, ip addresses
and urls of the station's services are read with decouple's config() and have
no default here, so the repository does not describe the crew network. a blank
value switches the feature behind it off. .env.example lists every entry.
"""

from decouple import config

# CONFIG BEGIN ######################################################################
userdir = "/home/c-beam/users"
vuserdir = "/home/c-beam/vusers"
datafile = "/home/c-beam/c-beam.data"
logfile = config('CBEAM_LOGFILE', default='/var/log/c-beam/c-beam.log')
logindelta = 30
eta_timeout = 120
etd_timeout = 20
timeoutdelta = 600
ttsgreeting = "hallo %s, willkommen an bord"
ttsenabled = 1
sampledir = "/home/c-beam"
mqtt_client_name = config('MQTT_CLIENT_NAME', default='c-beam')
mqtt_client_password = config('MQTT_CLIENT_PASSWORD', default='')
# CONFIG END ########################################################################

# set MQTT_ENABLED=False for development away from the c-base network, so that
# publish() short-circuits instead of waiting on a broker it cannot reach
mqtt_enabled = config('MQTT_ENABLED', default=True, cast=bool)
mqtt_server = config('MQTT_SERVER', default='')
mqtt_server_tls = config('MQTT_SERVER_TLS', default=False, cast=bool)
mqtt_server_cert = config('MQTT_SERVER_CERT', default='/etc/ssl/certs/c-beam-mqtt.crt')

# the airlock led stripe listens on the broker (c_leuse_leds.py in
# github.com/c-base/c_leuse subscribes to c_leuse/+ and only acts on this one)
c_leuse_led_topic = config('C_LEUSE_LED_TOPIC', default='c_leuse/led_pattern')

# json-rpc endpoints of the collaborating c-base services. a blank url (the
# default) disables that client.
service_timeout = config('SERVICE_TIMEOUT', default=5, cast=int)
cout_url = config('COUT_URL', default='')
cerebrum_url = config('CEREBRUM_URL', default='')
monitord_url = config('MONITORD_URL', default='')
nerdctrl_cout_url = config('NERDCTRL_COUT_URL', default='')
c_leuse_c_out_url = config('C_LEUSE_C_OUT_URL', default='')
ampelrpc_url = config('AMPELRPC_URL', default='')
# the two names the pre-django daemon (c-beamd.py) knows these by
c_outurl = cout_url
monitorurl = monitord_url

# other station services, plain http. blank disables the feature.
# base url of the matelight (led wall) api, behind /api/v1/matelight/
matelight_url = config('MATELIGHT_URL', default='')
# json-rpc url of the altar, for setdigitalmeter
altar_url = config('ALTAR_URL', default='')
# where artefact_list gets the artefacts from: the guide's json list, and —
# for a guide that does not serve one yet — the first page of its html index
# (the pagination is followed). ARTEFACT_BASE_URL is what artefact_base_url
# hands to clients for building links. the guide (cbag3) is public, so unlike
# the crew-network services these have defaults; blank both lookups to turn
# the list off.
artefact_json_url = config('ARTEFACT_JSON_URL', default='https://cbag3.c-base.org/artefacts.json')
artefact_list_url = config('ARTEFACT_LIST_URL', default='https://cbag3.c-base.org/artefact/')
artefact_base_url = config('ARTEFACT_BASE_URL', default='https://cbag3.c-base.org/artefact/')
# base url of c-flo, whose pages the schaltergang opens on nerdctrl
c_flo_url = config('C_FLO_URL', default='')
# the url this c-beam is reached at from the crew network, for the c-beam
# pages the schaltergang opens on nerdctrl
cbeam_url = config('CBEAM_URL', default='')
# ldap server the rfid readers' tags are looked up on (/api/v1/usertag/seen/)
ldap_url = config('LDAP_URL', default='')

# the bar's price list (json over http, not json-rpc), read by get_prices().
# blank switches the lookup off — the price list is then empty.
nagus_pricelist_url = config('NAGUS_PRICELIST_URL', default='')

# the station's ai server (lemonade/llama.cpp behind an ollama-style facade) and
# the knowledge base behind the web assistant, see AI-ASSISTANT.md and
# ASSISTANT-TODO.md. the browser never talks to these directly; django does, so
# the qdrant key stays here. leave AI_URL empty to switch the assistant off.
ai_url = config('AI_URL', default='')
ai_model = config('AI_MODEL', default='gemma4:e4b')
ai_whisper_model = config('AI_WHISPER_MODEL', default='Whisper-Large-v3-Turbo')
ai_embed_model = config('AI_EMBED_MODEL', default='nomic-embed-text-v1-GGUF')
ai_connect_timeout = config('AI_CONNECT_TIMEOUT', default=5, cast=int)
ai_read_timeout = config('AI_READ_TIMEOUT', default=60, cast=int)
# qdrant. without RAG_KEY the station_knowledge tool is not offered to the model
rag_url = config('RAG_URL', default='')
rag_key = config('RAG_KEY', default='')
rag_collection = config('RAG_COLLECTION', default='cbase_knowledge')
# which source station_knowledge uses: 'qdrant' (above) or 'sandy', the station's
# own assistant with its rag, over its voice websocket (text only, 10 to 90 s)
knowledge_source = config('KNOWLEDGE_SOURCE', default='qdrant')
sandy_url = config('SANDY_URL', default='')
