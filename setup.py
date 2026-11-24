from setuptools import find_packages, setup

setup(
    name="shipping-notifier",
    version="1.0.0",
    description="Consumes order events from RabbitMQ and tracks shipments",
    url="https://github.com/ai-shadowman/external-deps-repo-2",
    packages=find_packages(exclude=["tests"]),
    python_requires=">=3.7,<3.8",
    install_requires=[
        "pika==0.13.1",
        "Flask==1.1.4",
        # Flask 1.1.4 allows newer releases of these that break it (MarkupSafe 2.1 drops soft_unicode).
        "Werkzeug==1.0.1",
        "Jinja2==2.11.3",
        "MarkupSafe==1.1.1",
        "itsdangerous==1.1.0",
        "click==7.1.2",
        "SQLAlchemy==1.3.24",
        "python-dateutil==2.8.1",
        "six==1.15.0",
    ],
)
