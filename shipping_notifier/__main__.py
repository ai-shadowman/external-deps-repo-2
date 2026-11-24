import argparse
import logging

from shipping_notifier import consumer
from shipping_notifier.config import Config
from shipping_notifier.store import ShipmentStore
from shipping_notifier.web import create_app


def main(argv=None):
    parser = argparse.ArgumentParser(prog="shipping_notifier")
    parser.add_argument("command", choices=["consume", "web"])
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    config = Config()
    if args.command == "consume":
        consumer.run(config)
    else:
        create_app(ShipmentStore(config.db_url)).run(host=config.web_host, port=config.web_port)


if __name__ == "__main__":
    main()
