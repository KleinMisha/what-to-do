import pytest

from what_to_do.tui.app import WhatToDoApp


@pytest.mark.asyncio
async def test_app_starts() -> None:
    app = WhatToDoApp()

    async with app.run_test():
        assert app.is_running
