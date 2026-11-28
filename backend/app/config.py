import logging
import os

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
_log = logging.getLogger("rlvnt.config")


def _load_ssm_secrets() -> None:
    prefix = os.getenv("AWS_SSM_PREFIX", "").strip().rstrip("/")
    if not prefix:
        return
    try:
        import boto3
        ssm = boto3.client("ssm", region_name=os.getenv("AWS_REGION", "eu-central-1"))
        paginator = ssm.get_paginator("get_parameters_by_path")
        for page in paginator.paginate(Path=prefix, Recursive=False, WithDecryption=True):
            for param in page.get("Parameters", []):
                key = param["Name"].rsplit("/", 1)[-1]
                if key and not os.getenv(key):
                    os.environ[key] = param["Value"]
        _log.info("Loaded SSM parameters from %s", prefix)
    except Exception as e:
        _log.warning("SSM parameter load skipped (%s): %s", prefix, type(e).__name__)


_load_ssm_secrets()

PRICE_EGP = 800  # flat price for every product
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
# Free model with tool calling. Override with OPENROUTER_MODEL; fallbacks are tried in order.
MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
FALLBACK_MODELS = [m for m in os.getenv("OPENROUTER_FALLBACKS", "google/gemma-4-31b-it:free,nvidia/nemotron-3-ultra-550b-a55b:free,google/gemma-4-26b-a4b-it:free").split(",") if m]
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
ALLOWED_ORIGINS = [o for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o]
MAX_TOOL_STEPS = 5

SHIPPING_EGP = 100
ORDER_EMAIL = os.getenv("ORDER_EMAIL", "youssefabady6@gmail.com")
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
ORDER_FROM = os.getenv("ORDER_FROM", "RLVNT Orders <onboarding@resend.dev>")
SIZES = ["S", "M", "L", "XL", "XXL"]
SUPPORT_EMAIL = "youssefabady6@gmail.com"
SUPPORT_PHONE = "+201270383409"


# Provider fallback chain. Each entry is only used when its key env var is set. All are legit free tiers,
# one key per provider. Order = priority. Override models with the *_MODEL env vars.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
PROVIDER_COOLDOWN_SECONDS = 90        # after a 429 / transient error
PROVIDER_DAILY_COOLDOWN_SECONDS = 1800  # when the 429 says the daily quota is gone
