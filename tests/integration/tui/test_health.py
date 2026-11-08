import pytest

from what_to_do.tui.app import WhatToDoApp


@pytest.mark.asyncio
async def test_app_starts_with_main_panels(tui_app: WhatToDoApp) -> None:
    """Health check"""
    async with tui_app.run_test():
        assert isinstance(tui_app, WhatToDoApp)
        assert tui_app.is_running
