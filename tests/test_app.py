import pytest
from streamlit.testing.v1 import AppTest

# Incidents needs live navigation for its page link; it is checked in the browser.
PAGES = ["shop", "command", "explorer", "evaluation", "mining", "analyse", "learn"]


@pytest.mark.parametrize("page", PAGES)
def test_every_view_renders(page):
    def script(name):
        import importlib

        importlib.import_module(f"views.{name}").render()

    app = AppTest.from_function(script, args=(page,), default_timeout=90).run()
    assert not app.exception


def test_app_starts():
    app = AppTest.from_file("../streamlit_app.py", default_timeout=90).run()
    assert not app.exception
