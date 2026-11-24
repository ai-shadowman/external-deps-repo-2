import os

EXCHANGE = "orders.events"
QUEUE = "shipping.notifier"
BINDING_KEY = "order.*"
PREFETCH_COUNT = 10


class ConfigError(Exception):
    pass


class Config(object):
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.rabbitmq_host = env.get("RABBITMQ_HOST", "localhost")
        self.rabbitmq_port = int(env.get("RABBITMQ_PORT", "5672"))
        # No defaults: credentials come from the environment or not at all.
        self.rabbitmq_user = env.get("RABBITMQ_USER")
        self.rabbitmq_password = env.get("RABBITMQ_PASSWORD")
        self.db_url = env.get("SHIPPING_DB_URL", "sqlite:///shipping.db")
        self.web_host = env.get("SHIPPING_WEB_HOST", "127.0.0.1")
        self.web_port = int(env.get("SHIPPING_WEB_PORT", "8080"))

    def broker_credentials(self):
        if not self.rabbitmq_user or not self.rabbitmq_password:
            raise ConfigError("RABBITMQ_USER and RABBITMQ_PASSWORD must be set")
        return self.rabbitmq_user, self.rabbitmq_password
