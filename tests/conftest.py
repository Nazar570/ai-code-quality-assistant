from collections.abc import Generator

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app

TESTING_CONFIG_KEY = "TESTING"


@pytest.fixture
def app() -> Generator[Flask, None, None]:
    application = create_app()
    application.config.update({TESTING_CONFIG_KEY: True})
    yield application


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()
