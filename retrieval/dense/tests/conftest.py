"""Shared pytest fixtures. scope="session" = built once per pytest run, reused by every test."""

import pytest

from search_numpy import load_model


@pytest.fixture(scope="session")
def model():
    # BGE-M3 on the GPU, loaded once. Only tests that take `model` as an argument pay for it.
    return load_model()
