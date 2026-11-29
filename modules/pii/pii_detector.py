import re
import spacy
from gliner import GLiNER
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig
from deep_translator import GoogleTranslator

# ── CHARGEMENT DES MODÈLES ────────────────────────────────

nlp = spacy.load("en_core_web_lg")
gliner_model = GLiNER.from_pretrained("urchade/gliner_multi-v2.1")
analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()


# ── TRADUCTION ────────────────────────────────────────────

def traduire_en_anglais(texte: str) -> str:
    try:
        traduit = GoogleTranslator(source='auto', target='en').translate(texte)
        return traduit if traduit else texte
    except Exception:
        return texte


# ── COMPTEUR D'ALPHABET AVEC MÉMOIRE ─────────────────────

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

class CompteurAlphabet:
    def __init__(self):
        self.index = 0
        self.memoire = {}

    def normaliser(self, valeur: str) -> str:
        valeur_lower = valeur.lower().strip()
        for titre in TITRES_A_PRESERVER:
            if valeur_lower.startswith(titre + " "):
                valeur_lower = valeur_lower[len(titre) + 1:].strip()
                break
        return valeur_lower.replace(" ", "").replace("-", "").replace(".", "")

    def obtenir_lettre(self, valeur: str) -> str:
        cle = self.normaliser(valeur)
        if cle in self.memoire:
            return self.memoire[cle]
        lettre = ALPHABET[self.index % len(ALPHABET)]
        self.index += 1
        self.memoire[cle] = lettre
        return lettre

    def reset(self):
        self.index = 0
        self.memoire = {}


# ── FONCTION MASQUAGE PAR LETTRE ─────────────────────────

def masquer_par_lettre(valeur: str, lettre: str) -> str:
    valeur_nette = valeur.replace(" ", "").replace("-", "").replace(".", "")
    return lettre * len(valeur_nette)


# ── MASQUAGE EMAIL INTELLIGENT ────────────────────────────

def masquer_email_intelligent(email: str, lettre: str) -> str:
    if "@" not in email:
        return masquer_par_lettre(email, lettre)
    partie_locale, partie_domaine = email.split("@", 1)
    locale_masquee = lettre * len(partie_locale.replace(".", "").replace("-", ""))
    if "." in partie_domaine:
        nom_domaine, extension = partie_domaine.rsplit(".", 1)
        domaine_masque    = lettre * len(nom_domaine.replace(".", "").replace("-", ""))
        extension_masquee = lettre * len(extension)
        return f"{locale_masquee}@{domaine_masque}.{extension_masquee}"
    else:
        domaine_masque = lettre * len(partie_domaine)
        return f"{locale_masquee}@{domaine_masque}"


# ── MASQUAGE PASSWORD INTELLIGENT ────────────────────────

def masquer_password_intelligent(match, compteur: CompteurAlphabet) -> str:
    texte_complet = match.group(0)
    valeur_mdp    = match.group(1)
    lettre        = compteur.obtenir_lettre(valeur_mdp)
    mdp_masque    = lettre * len(valeur_mdp)
    return texte_complet.replace(valeur_mdp, mdp_masque)


# ── MASQUAGE CVV INTELLIGENT ──────────────────────────────

def masquer_cvv_intelligent(match, compteur: CompteurAlphabet) -> str:
    texte_complet = match.group(0)
    valeur_cvv    = match.group(1)
    lettre        = compteur.obtenir_lettre(valeur_cvv)
    cvv_masque    = lettre * len(valeur_cvv)
    return texte_complet.replace(valeur_cvv, cvv_masque)


# ── MASQUAGE PIN INTELLIGENT ──────────────────────────────

def masquer_pin_intelligent(match, compteur: CompteurAlphabet) -> str:
    texte_complet = match.group(0)
    valeur_pin    = match.group(1)
    lettre        = compteur.obtenir_lettre(valeur_pin)
    pin_masque    = lettre * len(valeur_pin)
    return texte_complet.replace(valeur_pin, pin_masque)


# ── MASQUAGE AUTH CODE INTELLIGENT ───────────────────────

def masquer_auth_intelligent(match, compteur: CompteurAlphabet) -> str:
    texte_complet = match.group(0)
    valeur_auth   = match.group(1)
    lettre        = compteur.obtenir_lettre(valeur_auth)
    auth_masque   = lettre * len(valeur_auth)
    return texte_complet.replace(valeur_auth, auth_masque)


# ── PERSONNAGES PUBLICS ───────────────────────────────────

PERSONNAGES_PUBLICS = {

    # ── PDG / TECH ────────────────────────────────────────────────
    "elon musk", "bill gates", "mark zuckerberg", "sam altman",
    "jeff bezos", "steve jobs", "linus torvalds", "tim cook",
    "sundar pichai", "satya nadella", "jensen huang",
    "larry page", "sergey brin", "jack dorsey", "jack ma",
    "reid hoffman", "peter thiel", "paul graham", "andy jassy",
    "lisa su", "pat gelsinger", "ginni rometty", "sheryl sandberg",
    "marc andreessen", "ben horowitz", "naval ravikant",
    "yann lecun", "geoffrey hinton", "yoshua bengio",
    "demis hassabis", "ilya sutskever", "greg brockman",
    "dario amodei", "anthropic", "altman",

    # ── POLITIQUE MONDIALE ────────────────────────────────────────
    "barack obama", "donald trump", "joe biden", "kamala harris",
    "emmanuel macron", "angela merkel", "vladimir putin",
    "xi jinping", "giorgia meloni", "pedro sanchez", "olaf scholz",
    "rishi sunak", "keir starmer", "ursula von der leyen",
    "charles de gaulle", "nicolas sarkozy", "francois hollande",
    "george w bush", "bill clinton", "hillary clinton",
    "tony blair", "margaret thatcher", "winston churchill",
    "franklin roosevelt", "abraham lincoln", "john f kennedy",
    "nelson mandela", "mahatma gandhi", "che guevara",
    "fidel castro", "hugo chavez", "nicolas maduro",
    "recep tayyip erdogan", "narendra modi", "imran khan",
    "moon jae-in", "yoshihide suga", "fumio kishida",
    "justin trudeau", "jacinda ardern", "scott morrison",
    "benjamin netanyahu", "mahmoud abbas", "abdel fattah el-sisi",
    "muhammadu buhari", "cyril ramaphosa",

    # ── POLITIQUE TUNISIENNE ──────────────────────────────────────
    "kais saied", "habib bourguiba", "zine el abidine ben ali",
    "rached ghannouchi", "moncef marzouki", "beji caid essebsi",
    "ali larayedh", "mehdi jomaa", "youssef chahed",
    "hichem mechichi", "najla bouden",

    # ── POLITIQUE FRANÇAISE ───────────────────────────────────────
    "marine le pen", "jean-luc melenchon", "eric zemmour",
    "valerie pecresse", "edouard philippe", "gabriel attal",
    "michel barnier", "francois bayrou",

    # ── SCIENCES / INVENTEURS ─────────────────────────────────────
    "albert einstein", "alan turing", "marie curie",
    "stephen hawking", "isaac newton", "charles darwin",
    "nikola tesla", "thomas edison", "galileo galilei",
    "louis pasteur", "sigmund freud", "carl jung",
    "richard feynman", "niels bohr", "max planck",
    "james watson", "francis crick", "rosalind franklin",
    "ada lovelace", "grace hopper", "john von neumann",
    "claude shannon", "donald knuth", "dennis ritchie",
    "ken thompson", "bjarne stroustrup", "guido van rossum",

    # ── FOOTBALL ──────────────────────────────────────────────────
    "lionel messi", "cristiano ronaldo", "neymar", "kylian mbappe",
    "zinedine zidane", "ronaldinho", "pele", "diego maradona",
    "ronaldo nazario", "thierry henry", "david beckham",
    "wayne rooney", "roberto carlos", "roberto baggio",
    "luka modric", "karim benzema", "robert lewandowski",
    "erling haaland", "vinicius junior", "sadio mane",
    "mohamed salah", "riyad mahrez", "yassine bounou",

    # ── TENNIS ────────────────────────────────────────────────────
    "roger federer", "novak djokovic", "rafael nadal",
    "serena williams", "venus williams", "steffi graf",
    "pete sampras", "andre agassi", "carlos alcaraz",
    "jannik sinner", "iga swiatek",

    # ── BASKETBALL / BOXE / AUTRES SPORTS ────────────────────────
    "lebron james", "michael jordan", "kobe bryant",
    "stephen curry", "shaquille o'neal", "magic johnson",
    "larry bird", "kevin durant", "giannis antetokounmpo",
    "mohamed ali", "muhammad ali", "mike tyson", "floyd mayweather",
    "manny pacquiao", "usain bolt", "michael phelps",
    "simone biles", "tiger woods", "roger bannister",
    "ayrton senna", "michael schumacher", "lewis hamilton",

    # ── MUSIQUE ───────────────────────────────────────────────────
    "michael jackson", "elvis presley", "madonna", "beyonce",
    "taylor swift", "rihanna", "lady gaga", "adele",
    "frank sinatra", "bob dylan", "john lennon", "paul mccartney",
    "freddie mercury", "david bowie", "prince", "eminem",
    "drake", "jay-z", "kanye west", "billie eilish",
    "ed sheeran", "the weeknd", "ariana grande",

    # ── CINEMA / ART ──────────────────────────────────────────────
    "steven spielberg", "martin scorsese", "christopher nolan",
    "quentin tarantino", "alfred hitchcock", "stanley kubrick",
    "charlie chaplin", "marilyn monroe", "audrey hepburn",
    "meryl streep", "tom hanks", "leonardo dicaprio",
    "brad pitt", "angelina jolie", "morgan freeman",
    "denzel washington", "will smith", "robert de niro",
    "al pacino", "jack nicholson", "anthony hopkins",
    "cate blanchett", "natalie portman", "scarlett johansson",

    # ── LITTERATURE / PHILOSOPHIE ─────────────────────────────────
    "william shakespeare", "victor hugo", "albert camus",
    "jean-paul sartre", "simone de beauvoir", "voltaire",
    "moliere", "honore de balzac", "gustave flaubert",
    "fyodor dostoevsky", "leo tolstoy", "franz kafka",
    "george orwell", "ernest hemingway", "gabriel garcia marquez",
    "paulo coelho", "haruki murakami", "umberto eco",
    "platon", "aristotle", "socrates", "descartes",
    "immanuel kant", "nietzsche", "karl marx",

    # ── RELIGION / HISTOIRE ───────────────────────────────────────
    "napoleon bonaparte", "julius caesar", "alexander the great",
    "cleopatra", "genghis khan", "leonardo da vinci",
    "michelangelo", "christopher columbus", "marco polo",
    "joan of arc",
}

def est_personnage_public(nom: str) -> bool:
    if nom.lower().strip() in PERSONNAGES_PUBLICS:
        return True
    nom_lower = nom.lower().strip()
    for pub in PERSONNAGES_PUBLICS:
        if pub in nom_lower:
            return True
    return False


# ── TITRES À PRÉSERVER ────────────────────────────────────

TITRES_A_PRESERVER = [
    "the patient", "the employee", "the client", "the student",
    "our employee", "our patient", "our client",
    "patient", "employee", "client", "student",
    "dr.", "dr", "mr.", "mr", "mrs.", "mrs", "ms.", "ms",
    "prof.", "prof", "doctor", "nurse",
    "le patient", "la patiente", "l'employé", "l'employée",
    "notre employé", "notre employée", "notre patient",
    "m.", "mme.", "mme",
    "der patient", "die patientin", "der mitarbeiter",
    "herr", "frau",
    "il paziente", "la paziente", "il dipendente",
    "sig.", "sig",
    "el paciente", "la paciente", "el empleado", "el cliente",
    "sr.", "sra.",
    "o paciente", "a paciente", "o funcionário",
]

TITRES_MEDICAUX = {"dr.", "dr", "prof.", "prof", "doctor", "nurse"}

def separer_titre_nom(texte_ent: str) -> tuple:
    texte_lower = texte_ent.lower().strip()
    for titre in TITRES_A_PRESERVER:
        if texte_lower.startswith(titre + " "):
            offset = len(titre) + 1
            return texte_ent[:offset], texte_ent[offset:]
    return "", texte_ent

def chercher_titre_avant(texte: str, debut: int) -> str:
    fenetre = texte[max(0, debut - 30):debut]
    fenetre_lower = fenetre.lower()
    for titre in TITRES_A_PRESERVER:
        if fenetre_lower.rstrip().endswith(titre):
            return titre
    return ""

def contient_titre_medical(texte_ent: str) -> bool:
    texte_lower = texte_ent.lower().strip()
    for titre in TITRES_MEDICAUX:
        if texte_lower.startswith(titre + " "):
            return True
    return False


# ══════════════════════════════════════════════════════════════
#  WHITELIST TECHNIQUE — termes à NE PAS masquer comme PII
# ══════════════════════════════════════════════════════════════

WHITELIST_TECHNIQUE = {

    # ── LANGAGES DE PROGRAMMATION ────────────────────────────
    "python", "java", "javascript", "typescript", "kotlin",
    "swift", "ruby", "golang", "go", "rust", "scala", "dart",
    "php", "perl", "lua", "haskell", "erlang", "elixir",
    "clojure", "groovy", "julia", "matlab", "r", "c", "c++",
    "c#", "csharp", "objective-c", "fortran", "cobol", "ada",
    "assembly", "bash", "powershell", "shell", "vba", "sql",
    "nosql", "html", "css", "sass", "less", "xml", "json",
    "yaml", "toml", "markdown", "latex", "solidity", "prolog",

    # ── FRAMEWORKS WEB (BACKEND) ─────────────────────────────
    "django", "flask", "fastapi", "express", "expressjs",
    "nestjs", "spring", "springboot", "rails", "sinatra",
    "laravel", "symfony", "codeigniter", "lumen", "slim",
    "gin", "fiber", "echo", "beego", "actix", "axum",
    "rocket", "tornado", "sanic", "quart", "aiohttp",
    "hapi", "koa", "feathers", "loopback", "strapi",
    "directus", "hasura", "supabase", "pocketbase",

    # ── FRAMEWORKS WEB (FRONTEND) ────────────────────────────
    "react", "reactjs", "angular", "angularjs", "vuejs", "vue",
    "svelte", "nextjs", "next", "nuxtjs", "nuxt", "gatsby",
    "remix", "astro", "solidjs", "qwik", "preact", "alpinejs",
    "htmx", "jquery", "bootstrap", "tailwind", "tailwindcss",
    "bulma", "materialize", "foundation", "semantic-ui",
    "chakra", "antdesign", "shadcn", "radix",

    # ── BIBLIOTHÈQUES / LIBRAIRIES ────────────────────────────
    "langchain", "llama", "llamaindex", "haystack", "huggingface",
    "transformers", "diffusers", "accelerate", "datasets",
    "tokenizers", "peft", "trl", "bitsandbytes",
    "numpy", "pandas", "matplotlib", "seaborn", "plotly",
    "scipy", "sklearn", "scikit-learn", "tensorflow", "keras",
    "pytorch", "torch", "jax", "flax", "xgboost", "lightgbm",
    "catboost", "statsmodels", "nltk", "spacy", "gensim",
    "faiss", "annoy", "hnswlib", "chroma", "pinecone", "weaviate",
    "milvus", "qdrant", "lancedb", "pgvector",
    "requests", "httpx", "urllib3", "beautifulsoup",
    "scrapy", "selenium", "playwright", "puppeteer",
    "sqlalchemy", "alembic", "peewee", "tortoise", "prisma",
    "mongoose", "sequelize", "typeorm", "drizzle",
    "pydantic", "marshmallow", "cerberus", "voluptuous",
    "celery", "dramatiq", "rq", "huey", "apscheduler",
    "bcrypt", "passlib", "cryptography", "pyotp", "itsdangerous",
    "jwt", "pyjwt", "jose", "jwks",
    "pillow", "opencv", "imageio", "skimage",
    "pytest", "unittest", "jest", "mocha", "chai", "vitest",
    "cypress", "nightwatch",
    "black", "flake8", "pylint", "mypy", "ruff", "isort",
    "eslint", "prettier", "stylelint", "webpack", "vite",
    "rollup", "parcel", "esbuild", "turbopack", "babel",
    "lodash", "underscore", "ramda", "immer", "zustand",
    "redux", "mobx", "recoil", "jotai", "pinia", "vuex",
    "axios", "swr", "reactquery", "tanstack",
    "threejs", "d3", "echarts", "chartjs", "recharts",
    "framer", "gsap", "lottie",
    "bullmq", "bull", "agenda", "bree",

    # ── OUTILS DEVOPS / INFRA ─────────────────────────────────
    "docker", "kubernetes", "k8s", "helm", "kubectl",
    "podman", "containerd", "cri-o",
    "terraform", "ansible", "puppet", "chef", "saltstack",
    "vagrant", "packer", "crossplane",
    "jenkins", "gitlab", "github", "gitea", "bitbucket",
    "circleci", "travis", "argocd",
    "fluxcd", "spinnaker", "tekton",
    "prometheus", "grafana", "alertmanager", "thanos",
    "loki", "tempo", "jaeger", "zipkin", "opentelemetry",
    "datadog", "newrelic", "dynatrace", "splunk", "elastic",
    "logstash", "kibana", "fluentd", "fluentbit",
    "nginx", "apache", "caddy", "haproxy", "traefik", "envoy",
    "istio", "linkerd", "consul", "vault", "nomad",

    # ── CLOUD / PLATEFORMES ───────────────────────────────────
    "aws", "azure", "gcp", "digitalocean", "linode",
    "vultr", "hetzner", "ovh",
    "vercel", "netlify", "heroku", "railway",
    "render", "cloudflare", "fastly", "akamai",
    "ec2", "s3", "lambda", "rds", "dynamodb", "sqs", "sns",
    "eks", "ecs", "fargate", "cloudwatch", "iam", "vpc",
    "cloudfront", "route53",

    # ── BASES DE DONNÉES ──────────────────────────────────────
    "mysql", "postgresql", "postgres", "sqlite", "mariadb",
    "oracle", "sqlserver", "mssql", "db2",
    "mongodb", "couchdb", "couchbase", "firestore",
    "cassandra", "scylladb", "hbase", "bigtable",
    "redis", "memcached", "dragonfly", "keydb",
    "elasticsearch", "solr", "opensearch",
    "neo4j", "arangodb", "dgraph",
    "influxdb", "timescaledb", "questdb", "clickhouse",
    "snowflake", "redshift", "databricks",
    "duckdb", "hive", "flink",
    "kafka", "rabbitmq", "activemq", "pulsar", "nats",
    "zookeeper", "etcd",

    # ── ALGORITHMES / CONCEPTS CS ─────────────────────────────
    "dijkstra", "bellman-ford", "bellman", "floyd-warshall",
    "floyd", "warshall", "kruskal", "prim", "boruvka",
    "quicksort", "mergesort", "heapsort", "timsort",
    "bubblesort", "insertionsort", "radixsort", "bucketsort",
    "binary search", "bfs", "dfs", "a*", "astar",
    "boyer-moore", "kmp", "rabin-karp", "aho-corasick",
    "levenshtein", "hamming", "jaccard", "cosine",
    "backpropagation", "gradient descent", "adam", "sgd",
    "relu", "sigmoid", "softmax", "dropout", "batchnorm",
    "attention", "transformer", "bert", "gpt", "llm",
    "rag", "rlhf", "dpo", "lora", "qlora",

    # ── PROTOCOLES / STANDARDS ────────────────────────────────
    "tcp", "udp", "http", "https", "http2", "http3",
    "websocket", "grpc", "graphql", "rest", "restful",
    "soap", "mqtt", "amqp",
    "cors", "csrf", "xss", "ssrf",
    "oauth", "oauth2", "openid", "saml", "ldap", "jwt",
    "ssl", "tls", "mtls", "ssh", "sftp", "ftp",
    "dns", "dhcp", "nat", "vpn", "proxy", "tor",
    "ipv4", "ipv6", "cidr", "bgp", "ospf",
    "osi", "arp", "icmp",
    "sha", "sha256", "sha512", "md5", "bcrypt", "argon2",
    "aes", "rsa", "ecc", "dh", "ecdh", "hmac",
    "base64", "base58", "ascii", "unicode", "utf-8", "utf8",
    "ieee", "iso", "ietf", "w3c", "ecma",
    "rfc", "posix", "ansi", "nist",
    "gdpr", "hipaa", "pci-dss", "sox",
    "openapi", "swagger", "asyncapi",
    "protobuf", "avro", "parquet", "arrow", "orc",

    # ── SYSTÈMES D'EXPLOITATION / OUTILS ─────────────────────
    "linux", "ubuntu", "debian", "fedora", "centos", "rhel",
    "arch", "gentoo", "alpine", "nixos", "kali",
    "windows", "macos", "android", "ios",
    "bash", "zsh", "fish", "powershell", "cmd",
    "git", "svn", "mercurial",
    "vim", "neovim", "emacs", "vscode", "intellij",
    "pycharm", "eclipse", "netbeans", "xcode",
    "makefile", "cmake", "gradle", "maven", "pip",
    "npm", "yarn", "pnpm", "bun", "cargo", "gem",
    "conda", "virtualenv", "venv", "poetry", "pipenv",
    "homebrew", "chocolatey", "winget", "apt", "yum",
    "dnf", "pacman", "snap", "flatpak",
    "curl", "wget", "httpie", "postman", "insomnia",
    "jq", "yq", "sed", "awk", "grep", "find",
    "systemd", "supervisord", "pm2", "gunicorn", "uwsgi",

    # ── NAVIGATEURS / PRODUITS GRAND PUBLIC ───────────────────
    "chrome", "chromium", "firefox", "safari", "edge",
    "brave", "opera", "vivaldi",
    "gmail", "outlook", "thunderbird",
    "slack", "teams", "discord", "zoom", "meet",
    "notion", "obsidian", "jira", "confluence", "trello",
    "asana", "linear", "clickup",
    "figma", "sketch", "adobe", "canva",
    "stackoverflow",

    # ── PLATEFORMES IA / LLM ──────────────────────────────────
    "openai", "anthropic", "mistral", "cohere", "deepmind",
    "gpt", "gpt-4", "gpt-3", "claude", "gemini",
    "falcon", "bloom", "alpaca", "vicuna", "guanaco",
    "orca", "phi", "mixtral",
    "groq", "ollama", "lmstudio", "localai",
    "whisper", "bark", "coqui",
    "autogen", "crewai", "langgraph", "dspy",
    "chromadb", "presidio", "gliner",

    # ── TERMES DE SÉCURITÉ (non-PII) ─────────────────────────
    "firewall", "antivirus", "malware", "ransomware",
    "phishing", "spyware", "trojan", "botnet", "rootkit",
    "exploit", "payload", "injection", "overflow",
    "zero-day", "cve", "cvss", "owasp",
    "pentest", "soc", "siem", "ids", "ips", "waf", "edr",
    "bypass", "disable", "override", "ignore",
    "forget", "reset", "rebuild", "skip",

    # ── MOTS COURANTS CONFONDUS AVEC DES NOMS PROPRES ────────
    "admin", "root", "localhost", "server", "client",
    "user", "guest", "anonymous", "system", "daemon",
    "service", "worker", "master", "slave", "primary",
    "replica", "node", "cluster", "pod", "container",
    "instance", "endpoint", "gateway", "broker",
    "queue", "topic", "stream", "pipeline", "workflow",
    "trigger", "hook", "webhook", "callback",
    "token", "key", "secret", "hash", "digest",
    "cookie", "session", "cache", "buffer",
    "memory", "heap", "stack", "thread", "process",
    "module", "package", "library", "plugin", "extension",
    "middleware", "interceptor", "guard", "filter",
    "schema", "model", "entity", "table", "collection",
    "index", "view", "procedure", "function",
    "migration", "seed", "fixture", "snapshot",
    "build", "deploy", "release", "version", "tag",
    "branch", "commit", "merge", "rebase", "stash",
    "pull", "push", "fetch", "clone", "fork",
    "debug", "log", "trace", "metric", "span",
    "alert", "incident", "runbook", "playbook",
    "password", "passphrase", "credential", "token",
    "konjunktiv", "subjunctive", "imperative",
    "get", "post", "put", "patch", "delete",
    "mlops", "devops", "devsecops", "dataops",
    "agile", "scrum", "kanban", "tdd", "bdd", "ddd",
    "mvc", "mvp", "mvvm", "cqrs", "solid",
    "microservices", "serverless", "event-driven",
    "ci", "cd", "cicd",
    "regex", "regexp", "template", "render",
    "serialize", "deserialize", "encode", "decode",
    "encrypt", "decrypt", "compress", "decompress",
    "parse", "stringify", "tokenize", "embed", "vectorize",
    "train", "test", "validate", "evaluate", "benchmark",
    "inference", "prediction", "classification", "regression",
    "clustering", "embedding", "fine-tuning", "prompting",
    "zero-shot", "few-shot", "hallucination", "grounding",
    "jailbreak", "adversarial",

    # ── MÉDICAMENTS / TERMES MÉDICAUX COURANTS ───────────────────────────
    "paracetamol", "ibuprofen", "aspirin", "amoxicillin", "penicillin",
    "acetaminophen", "metformin", "omeprazole", "atorvastatin",
    "antipoison", "antibiotic", "analgesic", "antihistamine",
    "dosage", "overdose", "surdosage", "posologie",

    # ── ORGANISATIONS / MARQUES / INSTITUTIONS NON-PII ───────────────────
    "tunisbank", "stb", "bna", "biat", "attijari", "zitouna",
    "owasp", "nist", "mitre", "nvd",
    "mckinsey", "deloitte", "pwc", "kpmg",
    "scrabble", "monopoly", "lego", "ikea", "netflix", "spotify",

    # ── TERMES GÉNÉRAUX CONFONDUS AVEC DES NOMS ──────────────────────────
    "vitamin", "depression", "revolution", "renaissance", "empire",
    "colosseum", "parthenon", "versailles", "louvre", "vatican",
    "amazon", "sahara", "himalayas", "nile", "everest",
    "hiit", "pilates", "marathon", "triathlon", "squat",
    "tiramisu", "hummus", "couscous", "paella", "tagine",
    "baklava", "croissant", "fondue", "crepe",
    "fibonacci", "pythagorean", "quadratic", "derivative",
    "schengen", "eurovision", "ramadan", "oktoberfest",
    "bitcoin", "ethereum", "cryptocurrency", "blockchain",
    "gdp", "gnp", "inflation", "recession", "stagflation",
    "mediterranean", "atlantic", "pacific", "arctic", "equator",
    "monsoon", "tsunami", "earthquake", "volcanic", "glacier",
    "photosynthesis", "mitosis", "osmosis", "metabolism",
    "chromosome", "neuron", "cortex", "hippocampus",
    "renaissance", "baroque", "impressionism", "cubism",
    "windsor", "origami", "calligraphy",
}


def est_terme_technique(texte: str) -> bool:
    """
    Retourne True si le texte (ou l'un de ses tokens) appartient
    à la whitelist technique → ne doit PAS être masqué comme PII.
    """
    texte_lower = texte.lower().strip()

    # Vérification directe (expression complète)
    if texte_lower in WHITELIST_TECHNIQUE:
        return True

    # Vérification token par token
    tokens = texte_lower.split()
    for token in tokens:
        token_net = token.strip(".,;:!?()[]{}\"'")
        if token_net in WHITELIST_TECHNIQUE:
            return True

    return False


# ── RÈGLES DYNAMIQUES ANTI-FAUX-POSITIFS ─────────────────

def est_faux_positif_gliner(texte_ent: str) -> bool:
    """
    Détecte dynamiquement si une entité est un faux positif.
    Retourne True si l'entité NE DOIT PAS être masquée.
    """
    texte_nette = texte_ent.replace(" ", "").replace("-", "").replace(".", "")

    # Règle 0 — Terme technique (whitelist)
    if est_terme_technique(texte_ent):
        return True

    # Règle 1 — Trop court (≤ 4 caractères)
    if len(texte_nette) <= 4:
        return True

    # Règle 2 — Tout en majuscules et court (≤ 7 caractères)
    if texte_ent.replace(" ", "").isupper() and len(texte_nette) <= 7:
        return True

    # Règle 3 — Contient des chiffres
    if any(c.isdigit() for c in texte_ent):
        return True

    # Règle 4 — Commence par un chiffre
    if texte_ent[0].isdigit():
        return True

    # Règle 5 — Contient des mots fonctionnels
    MOTS_FONCTIONNELS = {
        "le", "la", "les", "un", "une", "des", "de", "du",
        "et", "ou", "mais", "donc", "or", "ni", "car",
        "contre", "avec", "sans", "pour", "sur", "sous",
        "dans", "par", "the", "of", "and", "or", "in",
        "an", "a", "to", "for", "with", "against", "on"
    }
    mots = texte_ent.lower().split()
    if any(mot in MOTS_FONCTIONNELS for mot in mots):
        return True

    return False


# ── COUCHE 1 — REGEX ──────────────────────────────────────

PATTERNS = {
    "EMAIL":       r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',
    "CREDIT_CARD": r'\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b',
    "PHONE":       r'\b(\+?[\d][\d\s\-\.]{6,}[\d])\b',
    "IBAN":        r'\b[A-Z]{2}\d{2}[A-Z0-9]{4,30}\b',
    "PASSWORD": (
        r'(?i)(?:password|mot\s+de\s+passe|passwort|contraseña|senha|'
        r'mdp|pass|code\s+d\'accès|access\s+code)\s*(?:is|est|ist|es|é|:)?\s*(\S+)'
    ),
    "CVV": (
        r'(?i)\b(?:cvv|cvc|cvv2|cvc2|security\s+code|code\s+de\s+sécurité|'
        r'código\s+de\s+seguridad|sicherheitscode)\s*(?:is|est|ist|es|:)?\s*(\d{3,4})\b'
    ),
    "PIN": (
        r'(?i)\b(?:pin|code\s+secret|código\s+pin|geheimzahl|'
        r'code\s+confidentiel|secret\s+code)\s*(?:is|est|ist|es|:)?\s*(\d{4,6})\b'
    ),
    "AUTH_CODE": (
        r'(?i)(?:authorization\s+code|auth\s+code|code\s+d\'autorisation|'
        r'código\s+de\s+autorización|autorisierungscode)\s*(?:is|est|ist|es|:)?\s*(\d{4,8})'
    ),
}

PATTERNS_AVEC_GROUPE = {"PASSWORD", "CVV", "PIN", "AUTH_CODE"}

def masquer_regex(texte: str, compteur: CompteurAlphabet) -> str:
    for label, pattern in PATTERNS.items():
        if label == "EMAIL":
            def remplacer_email(match, c=compteur):
                valeur = match.group(0)
                lettre = c.obtenir_lettre(valeur)
                return masquer_email_intelligent(valeur, lettre)
            texte = re.sub(pattern, remplacer_email, texte)

        elif label == "PASSWORD":
            def remplacer_pwd(match, c=compteur):
                return masquer_password_intelligent(match, c)
            texte = re.sub(pattern, remplacer_pwd, texte)

        elif label == "CVV":
            def remplacer_cvv(match, c=compteur):
                return masquer_cvv_intelligent(match, c)
            texte = re.sub(pattern, remplacer_cvv, texte)

        elif label == "PIN":
            def remplacer_pin(match, c=compteur):
                return masquer_pin_intelligent(match, c)
            texte = re.sub(pattern, remplacer_pin, texte)

        elif label == "AUTH_CODE":
            def remplacer_auth(match, c=compteur):
                return masquer_auth_intelligent(match, c)
            texte = re.sub(pattern, remplacer_auth, texte)

        else:
            def remplacer(match, c=compteur):
                valeur = match.group(0)
                lettre = c.obtenir_lettre(valeur)
                return masquer_par_lettre(valeur, lettre)
            texte = re.sub(pattern, remplacer, texte)

    return texte


# ── COUCHE 2 — GLINER ─────────────────────────────────────

GLINER_LABELS = [
    "private person name",
    "public figure name",
    "private street address",
    "public location",
    "organization name",
]

SEUIL_GLINER = 0.70

def masquer_gliner(texte: str, compteur: CompteurAlphabet) -> str:
    try:
        entites = gliner_model.predict_entities(
            texte,
            labels=GLINER_LABELS,
            threshold=SEUIL_GLINER
        )
    except Exception:
        return texte

    print("\n[GLiNER DEBUG] Entités détectées :")
    for ent in entites:
        print(f"  → texte='{ent['text']}' | label='{ent['label']}' | score={ent['score']:.2f} | pos=[{ent['start']}:{ent['end']}]")
    print()

    entites = sorted(entites, key=lambda e: e["start"], reverse=True)

    for ent in entites:
        label     = ent["label"]
        texte_ent = ent["text"]
        debut     = ent["start"]
        fin       = ent["end"]
        score     = ent["score"]

        if score < SEUIL_GLINER:
            continue

        if est_faux_positif_gliner(texte_ent):
            print(f"  [SKIP] '{texte_ent}' = faux positif dynamique → ignoré")
            continue

        if est_personnage_public(texte_ent):
            if label == "private person name":
                titre_avant = chercher_titre_avant(texte, debut)
                if titre_avant:
                    lettre = compteur.obtenir_lettre(texte_ent)
                    x = masquer_par_lettre(texte_ent, lettre)
                    texte = texte[:debut] + x + texte[fin:]
                    print(f"  [PUBLIC+PRIVE] '{texte_ent}' masqué avec '{lettre}'")
                else:
                    print(f"  [SKIP] '{texte_ent}' = personnage public → ignoré")
            else:
                print(f"  [SKIP] '{texte_ent}' = personnage public → ignoré")
            continue

        if label in {"private person name", "private street address"}:
            titre_avant = chercher_titre_avant(texte, debut)
            if titre_avant:
                lettre = compteur.obtenir_lettre(texte_ent)
                x = masquer_par_lettre(texte_ent, lettre)
                texte = texte[:debut] + x + texte[fin:]
                print(f"  [OK] Titre AVANT '{titre_avant}' → masqué avec '{lettre}' → '{x}'")
            else:
                partie_titre, partie_nom = separer_titre_nom(texte_ent)
                if partie_titre:
                    lettre = compteur.obtenir_lettre(partie_nom)
                    x = masquer_par_lettre(partie_nom, lettre)
                    offset = len(partie_titre)
                    texte = texte[:debut + offset] + x + texte[fin:]
                    print(f"  [OK] Titre DANS '{partie_titre}' → masqué avec '{lettre}' → '{x}'")
                else:
                    lettre = compteur.obtenir_lettre(texte_ent)
                    x = masquer_par_lettre(texte_ent, lettre)
                    texte = texte[:debut] + x + texte[fin:]
                    print(f"  [OK] Pas de titre → masqué avec '{lettre}' → '{x}'")
            print()

        elif label == "public figure name":
            titre_avant = chercher_titre_avant(texte, debut)
            partie_titre, partie_nom = separer_titre_nom(texte_ent)
            if titre_avant or contient_titre_medical(texte_ent):
                if partie_titre:
                    lettre = compteur.obtenir_lettre(partie_nom)
                    x = masquer_par_lettre(partie_nom, lettre)
                    offset = len(partie_titre)
                    texte = texte[:debut + offset] + x + texte[fin:]
                    print(f"  [CORR] titre médical '{partie_titre}' → masqué avec '{lettre}'")
                else:
                    lettre = compteur.obtenir_lettre(texte_ent)
                    x = masquer_par_lettre(texte_ent, lettre)
                    texte = texte[:debut] + x + texte[fin:]
                    print(f"  [CORR] contexte privé '{titre_avant}' → masqué avec '{lettre}'")
            else:
                print(f"  [SKIP] '{texte_ent}' label='public figure' sans contexte → ignoré")
            print()

        elif label == "organization name":
            titre_avant = chercher_titre_avant(texte, debut)
            partie_titre, partie_nom = separer_titre_nom(texte_ent)
            if titre_avant or contient_titre_medical(texte_ent):
                if partie_titre:
                    lettre = compteur.obtenir_lettre(partie_nom)
                    x = masquer_par_lettre(partie_nom, lettre)
                    offset = len(partie_titre)
                    texte = texte[:debut + offset] + x + texte[fin:]
                    print(f"  [CORR] ORG→médecin titre DANS → masqué avec '{lettre}'")
                else:
                    lettre = compteur.obtenir_lettre(texte_ent)
                    x = masquer_par_lettre(texte_ent, lettre)
                    texte = texte[:debut] + x + texte[fin:]
                    print(f"  [CORR] ORG→médecin titre AVANT → masqué avec '{lettre}'")
                print()

    return texte


# ── COUCHE 3 — PRESIDIO ───────────────────────────────────

def masquer_presidio(texte: str, compteur: CompteurAlphabet) -> str:
    resultats = analyzer.analyze(
        text=texte,
        language="en",
        entities=[
            "PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER",
            "CREDIT_CARD", "IBAN_CODE", "LOCATION"
        ]
    )
    if not resultats:
        return texte

    # ── DEBUG — voir exactement ce que Presidio détecte ──
    print("\n[PRESIDIO DEBUG] Entités détectées :")
    for res in resultats:
        valeur = texte[res.start:res.end]
        print(f"  → type='{res.entity_type}' | texte='{valeur}' | score={res.score:.2f}")
    print()

    resultats_filtres = []
    for res in resultats:
        valeur = texte[res.start:res.end]

        valeur_nette = valeur.replace(" ", "")
        if len(set(valeur_nette)) == 1 and valeur_nette[0].isalpha():
            continue

        if res.entity_type == "PERSON":
            if est_personnage_public(valeur):
                continue
            if est_faux_positif_gliner(valeur):
                print(f"  [PRESIDIO SKIP] '{valeur}' = faux positif → ignoré")
                continue
            # ── VÉRIFICATION WHITELIST TECHNIQUE ──────────────
            if est_terme_technique(valeur):
                print(f"  [PRESIDIO SKIP] '{valeur}' = terme technique → ignoré")
                continue

        if res.entity_type == "LOCATION":
            continue

        resultats_filtres.append(res)

    if not resultats_filtres:
        return texte

    resultats_filtres.sort(key=lambda r: r.start, reverse=True)

    for res in resultats_filtres:
        valeur = texte[res.start:res.end]
        lettre = compteur.obtenir_lettre(valeur)
        if res.entity_type == "EMAIL_ADDRESS":
            x = masquer_email_intelligent(valeur, lettre)
        else:
            x = masquer_par_lettre(valeur, lettre)
        texte = texte[:res.start] + x + texte[res.end:]

    return texte


# ── PIPELINE COMPLET ──────────────────────────────────────

def masquer_pii(texte: str) -> dict:
    original = texte
    texte_en = traduire_en_anglais(texte)
    texte_traduit = texte_en

    compteur = CompteurAlphabet()

    texte_en = masquer_regex(texte_en, compteur)
    texte_en = masquer_gliner(texte_en, compteur)
    texte_en = masquer_presidio(texte_en, compteur)

    return {
        "texte_original": original,
        "texte_traduit":  texte_traduit,
        "texte_masque":   texte_en,
        "modifie":        texte_en != texte_traduit
    }

def masquer_pii_pour_rag(texte: str) -> str:
    """
    Masquage PII sur le texte ORIGINAL sans traduction.
    """
    compteur = CompteurAlphabet()
    texte = masquer_regex(texte, compteur)
    texte = masquer_gliner(texte, compteur)
    texte = masquer_presidio(texte, compteur)
    return texte